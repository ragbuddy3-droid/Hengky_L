import type { NextConfig } from "next";

// URL lama (berbahasa Indonesia) dialihkan permanen agar bookmark tetap berfungsi.
const LEGACY_ROUTES: Record<string, string> = {
  masuk: "login",
  daftar: "register",
  dokumen: "documents",
  soal: "questions",
};

const nextConfig: NextConfig = {
  reactStrictMode: true,
  // Keep "/documents/" as is: Next's slash redirect plus FastAPI's redirect back would point the browser at the backend host
  skipTrailingSlashRedirect: true,
  experimental: {
    agentUpgrade: "security",
  },
  // Production: proxy the API through this origin so the backend's SameSite=Lax cookies stay first-party
  rewrites() {
    const backend = process.env.BACKEND_URL;
    if (!backend) return [];
    return [
      // :path* drops a trailing slash, which FastAPI would answer with a redirect to the backend host
      { source: "/api/v1/:path*/", destination: `${backend}/api/v1/:path*/` },
      { source: "/api/v1/:path*", destination: `${backend}/api/v1/:path*` },
    ];
  },
  redirects() {
    return Object.entries(LEGACY_ROUTES).flatMap(([from, to]) => [
      { source: `/${from}`, destination: `/${to}`, permanent: true },
      { source: `/${from}/:path*`, destination: `/${to}/:path*`, permanent: true },
    ]);
  },
};

export default nextConfig;
