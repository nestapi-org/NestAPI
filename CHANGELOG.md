# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-12-05

### Added
- Initial public release of **NestAPI** (`nestapi-framework` on PyPI, `nestapi_framework` import package).
- **Modular Architecture (`@Module`)**: Full module graph resolution, provider encapsulation, re-exports, and circular module dependency detection.
- **IoC Dependency Injection Container (`@Injectable`)**: Type-hint-driven constructor injection supporting `Scope.SINGLETON`, `Scope.REQUEST`, and `Scope.TRANSIENT`, plus `ClassProvider`, `ValueProvider`, `FactoryProvider`, and ABC/interface binding.
- **Class-Based Controllers & Routing (`@Controller`)**: `@Get`, `@Post`, `@Put`, `@Patch`, `@Delete` decorators preserving full FastAPI parameter injection and OpenAPI/Swagger schema generation.
- **Request Lifecycle & AOP Primitives**:
  - Guards (`@UseGuards`, `CanActivate`)
  - Interceptors (`@UseInterceptors`, `Interceptor`, `CallHandler`)
  - Exception Filters (`@Catch`, `@UseFilters`, `ExceptionFilter`)
  - Class-based Middlewares (`NestMiddleware`, `MiddlewareConsumer`, `configure()`)
- **Application Factory**: `AppFactory.create(AppModule)` returning `Application` with `get_fastapi_instance()` and `run()`.
- **CLI Scaffolding**: `nestapi new`, `nestapi g module`, `nestapi g controller`, and `nestapi g service`.
- **Example Application**: Full Task Manager CRUD API in `examples/task_manager`.
