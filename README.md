# Glitz Royale Bags - Django Ecommerce App

A modern Django-based ecommerce application for luxury handbags and accessories.

## Features

- User authentication and profiles
- Product catalog with categories
- Shopping cart functionality
- Order management
- Paystack payment integration
- Google Analytics integration
- Admin dashboard
- Responsive design

## Local Development

### Prerequisites

- Python 3.11+
- Virtual environment (recommended)

### Setup

1. Clone the repository
2. Create virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Run migrations:
   ```bash
   python manage.py migrate
   ```

5. Seed the database (optional):
   ```bash
   python manage.py seed_catalog
   ```

6. Run development server:
   ```bash
   python manage.py runserver
   ```

## Containerized Workflows

### Local Development (macOS/Linux)

Use the development stack to run Django with the built-in server, backed by SQLite.

1. Review `.env.dev` and adjust values if needed (defaults are ready for SQLite).
2. Start the stack:
   ```bash
   docker compose -f docker-compose.dev.yml up --build
   ```
3. Visit http://localhost:8000.

The development service mounts your working tree into the container so code changes reload instantly. Migrations run automatically before the server starts.

### Production Deployment (Ubuntu + host MySQL)

1. Copy the template and provide real values:
   ```bash
   cp .env.prod.example .env.prod
   ```
2. Edit `.env.prod` with:
   - `SECRET_KEY`, `DEBUG=False`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`
   - Either a complete `DATABASE_URL` string or `MYSQL_*` credentials that point to the host MySQL instance (set `MYSQL_HOST=host.docker.internal` to reach the host OS)
   - Payment/analytics credentials as required
3. Build and start:
   ```bash
   docker compose -f docker-compose.prod.yml up -d --build
   ```
4. Logs and lifecycle:
   ```bash
   docker compose -f docker-compose.prod.yml logs -f web
   docker compose -f docker-compose.prod.yml down
   ```

The production service uses the `prod` build target (Gunicorn) and runs `collectstatic` and migrations before launching. Static assets and media are persisted via named Docker volumes (`staticfiles`, `media`). Mount host directories instead if you prefer to manage them outside of Docker.

### Connecting to the Host MySQL Server

- Ensure the MySQL daemon listens on the server's private address (e.g., `127.0.0.1` or `0.0.0.0`).
- With Docker 20.10+, the special hostname `host.docker.internal` (provided via `extra_hosts`) resolves to the host from inside the container.
- Example production database settings:
  ```env
  DATABASE_URL=mysql://db_user:db_password@host.docker.internal:3306/glitzroyale
  # or, equivalently
  MYSQL_HOST=host.docker.internal
  MYSQL_PORT=3306
  MYSQL_USER=db_user
  MYSQL_PASSWORD=db_password
  MYSQL_DATABASE=glitzroyale
  ```

### Helpful Compose Commands

```bash
# Development stack
docker compose -f docker-compose.dev.yml up --build
docker compose -f docker-compose.dev.yml down

# Production stack
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml logs -f web
docker compose -f docker-compose.prod.yml exec web python manage.py createsuperuser
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `SECRET_KEY` | Django secret key | Development key |
| `DEBUG` | Enable/disable debug mode | `True` |
| `ALLOWED_HOSTS` | Comma-separated allowed hosts | Empty |
| `CSRF_TRUSTED_ORIGINS` | Comma-separated trusted origins | Empty |
| `DATABASE_URL` | Database connection URL | SQLite |
| `MYSQL_HOST` | Hostname for MySQL (used to build URL) | Empty |
| `MYSQL_PORT` | MySQL port | `3306` |
| `MYSQL_USER` | MySQL username | `root` |
| `MYSQL_PASSWORD` | MySQL password | Empty |
| `MYSQL_DATABASE` | MySQL database name | Empty |
| `DATABASE_CONN_MAX_AGE` | Persistent DB connection age (seconds) | `600` |
| `DATABASE_SSL_REQUIRE` | Require SSL for DB (`true`/`false`) | `false` |
| `STATIC_URL` | Static files URL prefix | `static/` |
| `STATIC_ROOT` | Static files directory | `BASE_DIR/staticfiles` |
| `MEDIA_URL` | Media files URL prefix | `media/` |
| `MEDIA_ROOT` | Media files directory | `BASE_DIR/media` |
| `PAYSTACK_PUBLIC_KEY` | Paystack public key | Empty |
| `PAYSTACK_SECRET_KEY` | Paystack secret key | Empty |
| `PAYSTACK_CURRENCY` | Paystack currency | `NGN` |
| `GA_MEASUREMENT_ID` | Google Analytics ID | Empty |

## Database

- **Development**: SQLite (automatic)
- **Production**: External MySQL server

## Static Files

Static files are collected into the `staticfiles` volume before Gunicorn starts. Serve them via a reverse proxy (e.g., Nginx on the host) or sync to object storage.

## SSL/HTTPS

For production, configure SSL certificates in Nginx. Consider using Let's Encrypt with Certbot.

## Deployment to AWS/GitLab

1. Push code to GitLab repository
2. Set up CI/CD pipeline for automated deployment
3. Configure AWS EC2 instance with Docker
4. Use AWS RDS for production database (optional)
5. Set up domain and SSL certificates

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

This project is licensed under the MIT License.
