/** Defines tsup.config behavior for the PayPal Agent Toolkit. */

import { defineConfig } from 'tsup';

export default defineConfig([{
    entry: ["src/ai-sdk/index.ts"],
    outDir: "ai-sdk",
    format: ["cjs", "esm"],
    dts: true,
    clean: true,
    bundle: true,
    splitting: false,
    minify: true,
},
{
    entry: ['src/modelcontextprotocol/index.ts'],
    outDir: "mcp",
    clean: true,
    dts: true,
    format: ['cjs', 'esm'],
    sourcemap: true,
    target: 'node18',
},
{
    entry: ['src/langchain/index.ts'],
    outDir: "langchain",
    dts: true,
    format: ['cjs', 'esm'],
    sourcemap: true,
},
{
    entry: ['src/openai/index.ts'],
    outDir: "openai",
    dts: true,
    format: ['cjs', 'esm'],
    sourcemap: true,
},
{
    entry: ['src/bedrock/index.ts'],
    outDir: "bedrock",
    dts: true,
    format: ['cjs', 'esm'],
    sourcemap: true,
}
]);
