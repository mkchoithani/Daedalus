import path from 'node:path'
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// PORTAL_BASE=/Daedalus/ for GitHub Pages; default '/' keeps local dev unchanged.
export default defineConfig({
  base: process.env.PORTAL_BASE ?? '/',
  plugins: [react(), tailwindcss()],
  resolve: { alias: { '@': path.resolve(import.meta.dirname, './src') } },
  // Specs and the actuator catalog live outside portal/ and are imported at build time.
  build: {
    // The largest chunk is three.js itself (~740 kB, one library), loaded only when the 3D stage mounts.
    chunkSizeWarningLimit: 800,
    rolldownOptions: {
      output: {
        // Split the lazily loaded 3D stage into cacheable vendor chunks.
        codeSplitting: {
          groups: [
            // React is shared by every page; give it its own group so the 3D groups don't capture it.
            { name: 'react', test: /node_modules[\\/](react|react-dom|scheduler)[\\/]/, priority: 10 },
            { name: 'three', test: /node_modules[\\/]three[\\/]/, priority: 3 },
            { name: 'postprocessing', test: /node_modules[\\/](postprocessing|@react-three[\\/]postprocessing|n8ao)[\\/]/, priority: 2 },
            { name: 'r3f', test: /node_modules[\\/](@react-three|three-stdlib|camera-controls|@monogrid|troika-[^\\/]+|maath|meshline|stats-gl|three-mesh-bvh|@use-gesture|zustand|its-fine|suspend-react|react-use-measure)[\\/]/, priority: 1 },
          ],
        },
      },
    },
  },
  server: { port: 5173, fs: { allow: ['..'] } },
})
