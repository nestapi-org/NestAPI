---
title: API Reference
description: Complete public symbol reference exported by nestapi_framework.
---

All primary symbols are exported from `nestapi_framework`:

## Core & Decorators
- `AppFactory.create(root_module, *, title="NestAPI Application", version="0.1.0", **fastapi_kwargs) -> Application`
- `Application`: `get_fastapi_instance()`, `use_global_guards()`, `use_global_interceptors()`, `use_global_filters()`, `resolve(token, module_cls=None)`, `run(host, port)`
- `DIContainer`: `resolve()`, `instantiate_class()`
- `@Module(imports=(), controllers=(), providers=(), exports=())`
- `@Injectable(scope=Scope.SINGLETON)`
- `@Controller(prefix="", *, tags=None)`
- `@Get`, `@Post`, `@Put`, `@Patch`, `@Delete`
- `@UseGuards`, `@UseInterceptors`, `@UseFilters`, `@Catch`

## Interfaces, Providers & Lifecycle
- `Scope` (`SINGLETON`, `REQUEST`, `TRANSIENT`), `HttpMethod`
- `ClassProvider`, `ValueProvider`, `FactoryProvider`
- `ExecutionContext`, `CanActivate`, `CallHandler`, `Interceptor`, `ExceptionFilter`
- `NestMiddleware`, `MiddlewareConsumer`, `NestModule`
- `OnModuleInit`, `OnApplicationBootstrap`, `OnModuleDestroy`, `BeforeApplicationShutdown`, `OnApplicationShutdown`

## Database & Optimization
- `PrismaModule.for_root(datasource_url=None, log_queries=False, *, client_factory=None)`
- `PrismaConfig`, `PrismaService`, `Transactional`
- `BaseRepository[TModel, TCreateDTO, TUpdateDTO]`
- `BaseDataLoader[TKey, TValue]`
- `QueryProfilerInterceptor`, `NPlusOneDetectedException`
- `CursorPageQuery`, `PaginatedResponse[T]`

## Typing, Concurrency & Exceptions
- `BaseDTO`, `ImmutableDTO`, `ApiResponse[T]`, `ErrorResponse`, `to_camel`
- `RequestContext`, `RequestContextData`, `RequestContextMiddleware`, `QueryMetric`, `QueryMetrics`
- `AsyncTaskRunner`, `Timeout`, `Retry`, `RunInThreadPool`
- `NestAPIException`, `CircularDependencyException`, `ProviderNotFoundException`, `HttpException`, `BadRequestException`, `UnauthorizedException`, `ForbiddenException`, `NotFoundException`, `ConflictException`, `UnprocessableEntityException`, `InternalServerErrorException`, `GatewayTimeoutException`
