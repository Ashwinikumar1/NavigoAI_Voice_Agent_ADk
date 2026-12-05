/**
 * Client configuration.
 *
 * SERVER_URL is the WebSocket endpoint of the NaviGo AI server.
 *   - Local development: ws://localhost:8080 (default)
 *   - Deployed: wss://<your-server-host>, e.g. your Cloud Run service URL
 *
 * You can also override it without editing this file by adding
 * ?server=wss://<your-server-host> to the page URL.
 */
window.NAVIGO_CONFIG = {
    SERVER_URL: new URLSearchParams(window.location.search).get('server') || 'ws://localhost:8080',
};
