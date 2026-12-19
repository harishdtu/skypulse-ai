import type { NextConfig } from "next";
const config: NextConfig = {
  output: "export",
  basePath: process.env.DEMO_BASE_PATH || "",
  trailingSlash: true,
  devIndicators: false,
};
export default config;
