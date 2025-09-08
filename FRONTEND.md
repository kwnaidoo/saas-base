# Frontend Assets Setup

This project uses local bundling for all frontend assets including Tailwind CSS, fonts, Font Awesome, and Chart.js. This document explains how to work with the frontend build process.

## Prerequisites

- Node.js installed on your machine
- npm (Node package manager)

## Available Commands

- `npm run build:css` - Builds the Tailwind CSS file once (development mode)
- `npm run build:css:prod` - Builds a minified and optimized Tailwind CSS file for production
- `npm run build:js` - Builds the JavaScript bundles (development mode)
- `npm run build:js:prod` - Builds minified JavaScript bundles for production
- `npm run build` - Builds both CSS and JS (development mode)
- `npm run build:prod` - Builds both CSS and JS for production (minified)
- `npm run watch:css` - Watches for changes in CSS files and rebuilds automatically
- `npm run watch:js` - Watches for changes in JS files and rebuilds automatically
- `npm run watch` or `npm run dev` - Watches for changes in both CSS and JS files

## Files

### CSS
- `tailwind.config.js` - Contains the Tailwind configuration including custom colors, fonts, and animations
- `postcss.config.js` - PostCSS configuration
- `static/css/input.css` - Input CSS file with Tailwind directives, font imports, and Font Awesome
- `static/css/tailwind.css` - Output compiled CSS file (generated with all dependencies bundled)

### JavaScript
- `webpack.config.js` - Webpack configuration for bundling JavaScript files
- `static/js/chart-bundle.js` - Input JS file with Chart.js imports and chart initialization code
- `static/js/dist/chart-bundle.min.js` - Output minified JS bundle (generated)

## Development Workflow

### CSS Changes
If you need to modify the theme, colors, or add custom styles:
1. Edit the `tailwind.config.js` file for Tailwind-specific changes
2. Edit the `static/css/input.css` file for custom styles or imports
3. Run `npm run build:css` (or `npm run watch:css` for continuous rebuilding)

### JavaScript Changes
If you need to modify Chart.js functionality:
1. Edit the `static/js/chart-bundle.js` file 
2. Run `npm run build:js` (or `npm run watch:js` for continuous rebuilding)

### Complete Rebuild
To rebuild all assets at once:
1. Run `npm run build` for development builds
2. Run `npm run build:prod` for production builds

## Theme Configuration

The theme has the following custom configuration:

- Custom colors:
  - primary: '#5DDED6'
  - secondary: '#8b5cf6'
  - dark: '#1e293b'
- Custom font:
  - sans: ['Inter', 'sans-serif']
- Custom animation:
  - 'float': Animation that moves elements up and down

## Development Workflow

1. Run `npm run dev` to start the Tailwind CLI in watch mode
2. Make changes to your HTML templates or Tailwind configuration
3. The CSS will automatically rebuild when changes are detected
4. Refresh your browser to see the changes

## Production

For production builds, run `npm run build:prod` to generate a minified and optimized CSS file. This:

1. Removes all unused CSS classes, significantly reducing file size
2. Minifies the output by removing whitespace and comments
3. Optimizes the CSS for production use

The production build process scans all template files and Python views defined in the `content` section of `tailwind.config.js` to identify used classes. Only the CSS classes that are actually used will be included in the final build.

## Bundled Resources

### CSS Bundle
The CSS file includes:

1. Tailwind CSS styles
2. Inter font from Google Fonts 
3. Font Awesome icons

### JavaScript Bundle
The JavaScript bundle includes:

1. Chart.js library
2. Custom chart initialization code

All resources are bundled and minified into single files. This approach has several benefits:
- Reduces HTTP requests (fewer network calls)
- Enables best practices like code-splitting and tree-shaking
- Improves page load performance with smaller file sizes
- Makes deployment easier with fewer dependencies
- Reduces reliance on external CDNs

## CSS Purging

The `tailwind.config.js` file is configured to scan the following locations for used CSS classes:

```javascript
content: [
  "./templates/**/*.html",
  "./templates/**/*.{html,js}",
  "./accounts/**/*.py",
  "./billing/**/*.py",
  "./websites/**/*.py",
  "./background_jobs/**/*.py"
]
```

If you add new directories or file types that may contain Tailwind classes, make sure to update this configuration.
