const API_URL = process.env.API_URL ?? "http://localhost:8000";

/** @type {import('next').NextConfig} */
const nextConfig = {
  // Proxy to Django so the browser sees one origin (no CORS package needed).
  // The trailing slash is added here because Django expects it.
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${API_URL}/api/:path*/` }];
  },
};

export default nextConfig;
