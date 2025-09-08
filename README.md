# Saas Base

A Django SaaS template with auth, billing, background jobs, and a simple dashboard.

## Setup

### Django Setup

1. Install Python dependencies: `pip install -r requirements.txt`
2. Configure your database
3. Run migrations: `python manage.py migrate`
4. Start the server: `python manage.py runserver`

### Frontend Assets Setup

The project uses bundled frontend assets with local processing instead of CDNs:

1. Install Node.js dependencies: `npm install`
2. Build all assets: `npm run build` (or `npm run build:prod` for production)
3. For development with auto-rebuilding: `npm run dev`

The build process handles:
- Tailwind CSS with custom configuration
- Font imports (Google Fonts)
- Font Awesome icons
- Chart.js library

For more details on the frontend setup, see [FRONTEND.md](FRONTEND.md).
