# Organization Management Service

A multi-tenant backend system built with FastAPI and MongoDB that supports creating and managing organizations with dynamic collection creation. The system maintains a Master Database for global metadata and creates dedicated MongoDB collections for each organization, implementing secure JWT-based authentication.

## Features

- 🏢 **Multi-tenant Architecture**: Each organization gets its own dedicated MongoDB collection
- 🔐 **Secure Authentication**: JWT-based authentication with bcrypt password hashing
- 📊 **Dynamic Collection Management**: Automatic creation and management of organization-specific collections
- 🔄 **Data Migration**: Seamless data migration when updating organization names
- ✅ **Input Validation**: Comprehensive validation using Pydantic models
- 📝 **API Documentation**: Auto-generated OpenAPI/Swagger documentation
- 🧪 **Comprehensive Testing**: Unit tests, property-based tests, and integration tests

## Architecture

The service follows a clean, layered architecture:

```
┌─────────────────────────────────────────┐
│         API Layer (FastAPI)             │
│  Organization Routes | Admin Routes     │
└─────────────────────────────────────────┘
                  │
┌─────────────────────────────────────────┐
│          Service Layer                   │
│  OrganizationService | AuthService      │
└─────────────────────────────────────────┘
                  │
┌─────────────────────────────────────────┐
│        Repository Layer                  │
│  OrgRepo | AdminRepo | CollectionMgr    │
└─────────────────────────────────────────┘
                  │
┌─────────────────────────────────────────┐
│      Database Layer (MongoDB)            │
│  Master DB | Dynamic Org Collections    │
└─────────────────────────────────────────┘
```

## Prerequisites

- Python 3.9 or higher
- MongoDB 4.4 or higher (local or cloud instance)
- pip (Python package manager)

## Installation

### 1. Clone the Repository

```bash
git clone <repository-url>
cd org-management-service
```

### 2. Create Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root by copying the example:

```bash
cp .env.example .env
```

Edit the `.env` file with your configuration:

```env
# Database Configuration
MONGODB_URL=mongodb+srv://user:password@cluster.mongodb.net/dbname
DATABASE_NAME=org_management

# JWT Configuration
JWT_SECRET_KEY=your-secret-key-here-change-in-production
JWT_ALGORITHM=HS256
JWT_EXPIRATION_HOURS=24

# Security Configuration
BCRYPT_ROUNDS=12
PASSWORD_MIN_LENGTH=8

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000
```

#### Environment Variable Details

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `MONGODB_URL` | MongoDB connection string | - | Yes |
| `DATABASE_NAME` | Name of the master database | `org_management` | Yes |
| `JWT_SECRET_KEY` | Secret key for JWT token signing | - | Yes |
| `JWT_ALGORITHM` | Algorithm for JWT encoding | `HS256` | No |
| `JWT_EXPIRATION_HOURS` | Token expiration time in hours | `24` | No |
| `BCRYPT_ROUNDS` | Bcrypt hashing rounds | `12` | No |
| `PASSWORD_MIN_LENGTH` | Minimum password length | `8` | No |
| `API_HOST` | API server host | `0.0.0.0` | No |
| `API_PORT` | API server port | `8000` | No |

**Important Security Notes:**
- Generate a strong, random `JWT_SECRET_KEY` for production
- Use a secure MongoDB connection string with authentication
- Never commit the `.env` file to version control

## Running the Application

### Development Mode

Run the application with auto-reload enabled:

```bash
python -m app.main
```

Or using uvicorn directly:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Production Mode

For production, use uvicorn with multiple workers:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

The application will be available at:
- API: `http://localhost:8000`
- Interactive API docs (Swagger): `http://localhost:8000/docs`
- Alternative API docs (ReDoc): `http://localhost:8000/redoc`

## API Endpoints

### Health Check

#### GET /
Check if the service is running.

```bash
curl http://localhost:8000/
```

Response:
```json
{
  "service": "Organization Management Service",
  "status": "running",
  "version": "1.0.0"
}
```

#### GET /health
Health check endpoint.

```bash
curl http://localhost:8000/health
```

Response:
```json
{
  "status": "healthy",
  "service": "Organization Management Service"
}
```

### Organization Management

#### POST /org/create
Create a new organization with an admin user.

```bash
curl -X POST http://localhost:8000/org/create \
  -H "Content-Type: application/json" \
  -d '{
    "organization_name": "acme_corp",
    "email": "admin@acme.com",
    "password": "SecurePass123!"
  }'
```

Response (201 Created):
```json
{
  "organization_name": "acme_corp",
  "collection_name": "org_acme_corp",
  "admin_email": "admin@acme.com",
  "created_at": "2024-12-12T10:30:00.000Z"
}
```

Error Response (409 Conflict - Duplicate):
```json
{
  "error": {
    "type": "DuplicateOrganizationError",
    "message": "Organization with name 'acme_corp' already exists"
  }
}
```

#### GET /org/get
Retrieve organization details by name.

```bash
curl -X GET "http://localhost:8000/org/get?organization_name=acme_corp"
```

Response (200 OK):
```json
{
  "organization_name": "acme_corp",
  "collection_name": "org_acme_corp",
  "admin_email": "admin@acme.com",
  "created_at": "2024-12-12T10:30:00.000Z"
}
```

Error Response (404 Not Found):
```json
{
  "error": {
    "type": "OrganizationNotFoundError",
    "message": "Organization 'acme_corp' not found"
  }
}
```

#### PUT /org/update
Update organization details (requires authentication).

```bash
curl -X PUT http://localhost:8000/org/update \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <your-jwt-token>" \
  -d '{
    "organization_name": "acme_corp",
    "email": "newemail@acme.com",
    "password": "NewSecurePass123!"
  }'
```

Response (200 OK):
```json
{
  "organization_name": "acme_corp",
  "collection_name": "org_acme_corp",
  "admin_email": "newemail@acme.com",
  "created_at": "2024-12-12T10:30:00.000Z"
}
```

Error Response (403 Forbidden):
```json
{
  "error": {
    "type": "AuthorizationError",
    "message": "Not authorized to update this organization"
  }
}
```

#### DELETE /org/delete
Delete an organization (requires authentication).

```bash
curl -X DELETE "http://localhost:8000/org/delete?organization_name=acme_corp" \
  -H "Authorization: Bearer <your-jwt-token>"
```

Response (200 OK):
```json
{
  "message": "Organization 'acme_corp' deleted successfully"
}
```

### Admin Authentication

#### POST /admin/login
Authenticate and receive a JWT token.

```bash
curl -X POST http://localhost:8000/admin/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@acme.com",
    "password": "SecurePass123!"
  }'
```

Response (200 OK):
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

Error Response (401 Unauthorized):
```json
{
  "error": {
    "type": "AuthenticationError",
    "message": "Invalid email or password"
  }
}
```

## Complete Workflow Example

Here's a complete workflow demonstrating the typical usage:

```bash
# 1. Create a new organization
curl -X POST http://localhost:8000/org/create \
  -H "Content-Type: application/json" \
  -d '{
    "organization_name": "techcorp",
    "email": "admin@techcorp.com",
    "password": "MySecurePassword123!"
  }'

# 2. Login to get JWT token
TOKEN=$(curl -X POST http://localhost:8000/admin/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@techcorp.com",
    "password": "MySecurePassword123!"
  }' | jq -r '.access_token')

# 3. Get organization details
curl -X GET "http://localhost:8000/org/get?organization_name=techcorp"

# 4. Update organization (authenticated)
curl -X PUT http://localhost:8000/org/update \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "organization_name": "techcorp",
    "email": "newadmin@techcorp.com",
    "password": "NewPassword456!"
  }'

# 5. Delete organization (authenticated)
curl -X DELETE "http://localhost:8000/org/delete?organization_name=techcorp" \
  -H "Authorization: Bearer $TOKEN"
```

## Testing

The project includes comprehensive testing with unit tests, property-based tests, and integration tests.

### Running All Tests

```bash
pytest
```

### Running Specific Test Types

```bash
# Run only unit tests
pytest tests/unit/

# Run only property-based tests
pytest tests/property/

# Run only integration tests
pytest tests/integration/

# Run with verbose output
pytest -v

# Run with coverage report
pytest --cov=app --cov-report=html
```

### Running Specific Test Files

```bash
# Test authentication service
pytest tests/unit/test_auth_service.py

# Test repositories
pytest tests/unit/test_repositories.py

# Test validators
pytest tests/unit/test_validators.py
```

### Test Structure

```
tests/
├── conftest.py              # Shared fixtures
├── unit/                    # Unit tests
│   ├── test_auth_service.py
│   ├── test_repositories.py
│   ├── test_validators.py
│   └── ...
├── property/                # Property-based tests (Hypothesis)
│   └── ...
└── integration/             # Integration tests
    └── ...
```

### Property-Based Testing

The project uses [Hypothesis](https://hypothesis.readthedocs.io/) for property-based testing, which automatically generates test cases to verify correctness properties across a wide range of inputs.

```bash
# Run property tests with more examples
pytest tests/property/ --hypothesis-show-statistics
```

## Project Structure

```
org-management-service/
├── app/
│   ├── __init__.py
│   ├── main.py                      # FastAPI application entry point
│   ├── config.py                    # Configuration management
│   ├── database.py                  # Database connection utilities
│   ├── api/
│   │   ├── dependencies.py          # FastAPI dependencies
│   │   ├── middleware.py            # Custom middleware
│   │   └── routes/
│   │       ├── organization.py      # Organization endpoints
│   │       └── admin.py             # Admin endpoints
│   ├── models/
│   │   ├── organization.py          # Organization model
│   │   ├── admin.py                 # Admin model
│   │   └── schemas.py               # Request/Response DTOs
│   ├── repositories/
│   │   ├── organization_repository.py
│   │   ├── admin_repository.py
│   │   └── collection_manager.py
│   ├── services/
│   │   ├── organization_service.py
│   │   ├── auth_service.py
│   │   └── exceptions.py            # Custom exceptions
│   └── utils/
│       └── validators.py            # Input validators
├── tests/
│   ├── conftest.py
│   ├── unit/
│   ├── property/
│   └── integration/
├── .env                             # Environment variables (not in git)
├── .env.example                     # Environment template
├── requirements.txt                 # Python dependencies
└── README.md                        # This file
```

## Error Handling

The API uses consistent error response format:

```json
{
  "error": {
    "type": "ErrorType",
    "message": "Human-readable error message",
    "details": {}
  }
}
```

### HTTP Status Codes

| Status Code | Description |
|-------------|-------------|
| 200 | Success |
| 201 | Created |
| 400 | Bad Request (validation error) |
| 401 | Unauthorized (authentication failed) |
| 403 | Forbidden (authorization failed) |
| 404 | Not Found |
| 409 | Conflict (duplicate resource) |
| 500 | Internal Server Error |

### Error Types

- `ValidationError`: Input validation failed
- `DuplicateOrganizationError`: Organization name already exists
- `OrganizationNotFoundError`: Organization not found
- `AuthenticationError`: Invalid credentials
- `AuthorizationError`: Insufficient permissions
- `DatabaseError`: Database operation failed
- `RequestValidationError`: Pydantic validation failed

## Security Considerations

### Password Security
- Passwords are hashed using bcrypt with 12 rounds
- Plaintext passwords are never stored
- Minimum password length: 8 characters
- Passwords longer than 72 bytes are pre-hashed with SHA256 before bcrypt (bcrypt limitation)

### JWT Security
- Tokens signed with HS256 algorithm
- Secret key stored in environment variables
- Token expiration: 24 hours (configurable)
- Tokens include admin_id and organization_id claims

### Input Validation
- Organization names: alphanumeric and underscores only
- Email validation using RFC 5322 standard
- Request size limits enforced
- NoSQL injection prevention through parameterized queries

### Authorization
- Protected endpoints require valid JWT token
- Admins can only modify/delete their own organization
- Token claims verified on every protected request

## Database Schema

### Master Database Collections

#### organizations
```json
{
  "_id": "ObjectId",
  "organization_name": "string (unique)",
  "collection_name": "string (unique)",
  "admin_id": "string",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

Indexes:
- `organization_name`: unique
- `admin_id`: non-unique

#### admins
```json
{
  "_id": "ObjectId",
  "email": "string (unique)",
  "password_hash": "string",
  "organization_id": "string",
  "created_at": "datetime"
}
```

Indexes:
- `email`: unique
- `organization_id`: non-unique

### Dynamic Organization Collections

Each organization gets a collection named `org_<organization_name>` with flexible schema for tenant-specific data.

## Troubleshooting

### Common Issues

#### MongoDB Connection Error
```
Error: Could not connect to MongoDB
```
**Solution**: Verify your `MONGODB_URL` in `.env` is correct and MongoDB is running.

#### JWT Token Invalid
```
Error: Could not validate credentials
```
**Solution**: Ensure the token hasn't expired and `JWT_SECRET_KEY` matches between token creation and validation.

#### Port Already in Use
```
Error: Address already in use
```
**Solution**: Change `API_PORT` in `.env` or stop the process using port 8000.

#### Import Errors
```
ModuleNotFoundError: No module named 'app'
```
**Solution**: Ensure you're running from the project root and virtual environment is activated.

### Debug Mode

Enable debug logging by setting the log level:

```bash
# In your .env or environment
LOG_LEVEL=DEBUG

# Or run with debug flag
uvicorn app.main:app --reload --log-level debug
```

## Development

### Code Style

The project follows PEP 8 style guidelines. Format code using:

```bash
# Install formatting tools
pip install black isort

# Format code
black app/ tests/
isort app/ tests/
```

### Type Checking

```bash
# Install mypy
pip install mypy

# Run type checking
mypy app/
```

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License.

## Support

For issues, questions, or contributions, please open an issue on the repository.

## Changelog

### Version 1.0.0
- Initial release
- Multi-tenant organization management
- JWT-based authentication
- Dynamic collection creation
- Comprehensive testing suite
