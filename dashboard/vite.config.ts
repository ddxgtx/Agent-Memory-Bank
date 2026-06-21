import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],

  // Tauri 需要固定端口
  server: {
    port: 5173,
    strictPort: true,
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
    },
  },

  // Tauri 在 Windows 上使用 UTF-8
  envPrefix: ["VITE_", "TAURI_"],

  // 构建配置
  build: {
    // Tauri 在 Windows 上使用 Chromium，macOS 上使用 WebKit
    target: ["es2021", "chrome100", "safari13"],
    // 默认使用 esbuild 压缩
    minify: "esbuild",
    // 不生成 sourcemap
    sourcemap: false,
  },
});
