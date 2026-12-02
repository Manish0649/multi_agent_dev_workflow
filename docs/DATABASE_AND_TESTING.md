# Database and automated testing policy

## Defaults

- The workflow application uses `sqlite:///./workflow.db` by default.
- Every newly generated project is instructed to use SQLite by default.
- The file writer rewrites hardcoded PostgreSQL connection URL defaults in generated Python/configuration files to `sqlite:///./app.db`.
- The automated test runner sets both `DATABASE_URL` and `SQLALCHEMY_DATABASE_URL` to a SQLite database inside that generated project's `.test-data/` directory before starting pytest.
- Test commands run with `shell=False`, a project-root working directory, a project-local Python import path, an allowlist, and a configurable timeout.

## Why two SQLite databases?

The workflow database stores projects, plans, approvals, and event history. A generated project's database belongs to that generated application. Automated checks use a separate test database so they do not depend on the user's application data or a locally running PostgreSQL server.

## Generated-project guidance

The Coding Agent prompt requires a single SQLAlchemy database module, an environment-based URL with a SQLite fallback, an overridable `get_db` dependency, and test fixtures using isolated SQLite. PostgreSQL-specific integration tests are outside the default SQLite-only MVP setup and must not use a developer's production credentials.

## Limitations

The file writer's URL normalization handles hardcoded PostgreSQL connection URLs. It cannot safely rewrite arbitrary database implementations or PostgreSQL-specific SQL. Generated code should follow the Coding Agent's mandatory SQLite standards. The test runner overrides environment-based URLs, but no generic runner can guarantee SQLite compatibility for applications that deliberately bypass environment configuration or depend on PostgreSQL-only features.

## Validation and automatic repair

- Before pytest, the runner compiles generated Python files and attempts to import a detected FastAPI entry point (`app.main`, `backend.app.main`, or `backend.main`).
- Syntax and import failures are returned as explicit validation stages, so errors such as a route referencing a missing Pydantic response schema are caught before pytest fixture loading.
- If compilation, application import, or pytest fails, the workflow sends the diagnostic and a bounded set of current generated source files back to the Coding Agent.
- The Coding Agent is asked to make a targeted repair, preserve working behavior, and avoid deleting or weakening tests. The default is up to two automatic repair attempts, configurable with `MAX_TEST_REPAIR_ATTEMPTS`.
- The workflow still records the final automated-check result for human review; an exhausted repair budget does not falsely mark failing tests as passed.
