// Vercel evaluates this configuration at build time. No frontend server is deployed.
const backend = process.env.RENDER_BACKEND_URL;
if (!backend) {
  throw new Error("Set RENDER_BACKEND_URL to your Render HTTPS service origin in Vercel.");
}

const origin = new URL(backend);
if (origin.protocol !== "https:" || origin.pathname !== "/" || origin.username || origin.password || origin.search || origin.hash) {
  throw new Error("RENDER_BACKEND_URL must be an HTTPS origin without a path or credentials.");
}

const proxiedPrefixes = ["api", "admin", "static", "private-media", "private-report", "download-invoice"];
const proxiedPaths = [
  "/export-appointments-csv/",
  "/export-payments-csv/",
  "/export-medical-records-csv/",
  "/health/",
];

// Vercel matches wildcard sources without a trailing slash exactly. Django
// REST resources require their trailing slash, including for POST requests.
const prefixRewrites = proxiedPrefixes.flatMap((prefix) => [
  `/${prefix}/`,
  `/${prefix}/:path*/`,
  `/${prefix}/:path*`,
]);

export const config = {
  framework: "vite",
  installCommand: "npm ci",
  buildCommand: "npm run build",
  outputDirectory: "dist",
  rewrites: [
    ...[...prefixRewrites, ...proxiedPaths].map((source) => ({ source, destination: origin.origin + source })),
    { source: "/:path*/", destination: "/index.html" },
    { source: "/:path*", destination: "/index.html" },
  ],
};
