/** @type {import('next').NextConfig} */
const apiOrigin =
  process.env.INTERNAL_API_URL ?? process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";

const nextConfig = {
  experimental: {
    typedRoutes: true
  },
  async rewrites() {
    return [
      { source: "/api/:path*", destination: `${apiOrigin}/api/:path*` },
      { source: "/health", destination: `${apiOrigin}/health` }
    ];
  }
};

export default nextConfig;
