import type { NextConfig } from "next";

const AGENT_URL = process.env.AGENT_URL ?? "http://localhost:8000";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  experimental: {},
  async rewrites() {
    return [
      {
        source: "/api/agent/:path*",
        destination: `${AGENT_URL}/:path*`,
      },
    ];
  },
};

export default nextConfig;

