# React frontend

Vite proxies API requests to the selected loopback server. React Router provides
fifteen destinations spanning the studios, research dashboards and application
reference. TanStack Query caches request state. Recharts renders reviewed
aggregates and Plotly renders an optional bounded stego surface.

The sidebar collapses on desktop and opens as an overlay on mobile. Theme
preferences stay in the browser. Charts include accessible data tables,
hover values, fullscreen controls and PNG and aggregate CSV export. The
[gallery](historical_gallery.md) also offers a paginated historical view with
lazy thumbnails and a full-size viewer. Dashboard, studio and gallery routes
load on demand. Historical browsing defers chart code until the interactive
tab is selected.

On Windows use npm.cmd for frontend commands. npm ci follows the checked-in
lock. npm run build runs TypeScript and creates the production dist directory.
The build warns about the optional, lazy-loaded Plotly chunk size.
