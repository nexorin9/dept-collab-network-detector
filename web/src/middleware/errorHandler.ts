/**
 * 科室协作网络缺口检测系统 - 错误处理中间件
 */

import { Request, Response, NextFunction } from 'express';
import { ApiError } from '../types';

// 自定义应用错误类
export class AppError extends Error {
  public statusCode: number;
  public isOperational: boolean;

  constructor(message: string, statusCode: number = 500) {
    super(message);
    this.statusCode = statusCode;
    this.isOperational = true;

    Error.captureStackTrace(this, this.constructor);
  }
}

// 错误处理中间件
export function errorHandler(
  err: Error | AppError,
  req: Request,
  res: Response,
  _next: NextFunction
): void {
  const statusCode = 'statusCode' in err ? err.statusCode : 500;
  const message = err.message || 'Internal server error';

  // 记录错误日志
  console.error(`[${new Date().toISOString()}] Error:`, {
    path: req.path,
    method: req.method,
    statusCode,
    message,
    stack: process.env.NODE_ENV === 'development' ? err.stack : undefined
  });

  // 构建错误响应
  const errorResponse: ApiError = {
    error: getErrorType(statusCode),
    message
  };

  // 开发环境下添加堆栈信息
  if (process.env.NODE_ENV === 'development') {
    (errorResponse as any).stack = err.stack;
  }

  res.status(statusCode).json(errorResponse);
}

// 根据状态码获取错误类型
function getErrorType(statusCode: number): string {
  switch (statusCode) {
    case 400:
      return 'Bad Request';
    case 401:
      return 'Unauthorized';
    case 403:
      return 'Forbidden';
    case 404:
      return 'Not Found';
    case 500:
      return 'Internal Server Error';
    case 502:
      return 'Bad Gateway';
    case 503:
      return 'Service Unavailable';
    default:
      return 'Error';
  }
}

// 异步处理包装器（用于包装异步路由处理器）
export function asyncHandler(
  fn: (req: Request, res: Response, next: NextFunction) => Promise<any>
) {
  return (req: Request, res: Response, next: NextFunction) => {
    Promise.resolve(fn(req, res, next)).catch(next);
  };
}

// 请求日志中间件
export function requestLogger(
  req: Request,
  res: Response,
  next: NextFunction
): void {
  const start = Date.now();

  res.on('finish', () => {
    const duration = Date.now() - start;
    const logLevel = res.statusCode >= 400 ? 'warn' : 'info';

    const logMessage = `[${new Date().toISOString()}] ${req.method} ${req.path} ${res.statusCode} ${duration}ms`;

    if (logLevel === 'warn') {
      console.warn(logMessage);
    } else {
      console.log(logMessage);
    }
  });

  next();
}

// 404 处理中间件
export function notFoundHandler(
  req: Request,
  res: Response,
  _next: NextFunction
): void {
  const error: ApiError = {
    error: 'Not Found',
    message: `Route ${req.method} ${req.path} not found`
  };
  res.status(404).json(error);
}
