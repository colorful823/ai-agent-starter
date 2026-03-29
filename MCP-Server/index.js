import dotenv from "dotenv";
import express from "express";
import { z } from "zod";
import { tavily } from "@tavily/core";
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StreamableHTTPServerTransport } from "@modelcontextprotocol/sdk/server/streamableHttp.js";

dotenv.config();

const PORT = Number(process.env.PORT || 3000);
const TAVILY_API_KEY = process.env.TAVILY_API_KEY;

const app = express();
app.use(express.json({ limit: "1mb" }));

function createMcpServer() {
  const server = new McpServer({
    name: "tavily-mcp-server",
    version: "1.0.0",
  });

  server.registerTool(
    "search_web",
    {
      title: "Search Web",
      description: "Search the web via Tavily Search API and return concise results.",
      inputSchema: {
        query: z.string().min(1).describe("Search query string"),
        max_results: z
          .number()
          .int()
          .min(1)
          .max(10)
          .optional()
          .describe("Maximum number of results, default 5"),
        search_depth: z
          .enum(["basic", "advanced"])
          .optional()
          .describe("Tavily search depth"),
      },
    },
    async ({ query, max_results = 5, search_depth = "basic" }) => {
      if (!TAVILY_API_KEY) {
        return {
          isError: true,
          content: [
            {
              type: "text",
              text: "TAVILY_API_KEY is not configured on the server.",
            },
          ],
        };
      }

      const client = tavily({ apiKey: TAVILY_API_KEY });
      const response = await client.search(query, {
        maxResults: max_results,
        searchDepth: search_depth,
      });

      return {
        content: [
          {
            type: "text",
            text: JSON.stringify(
              {
                query,
                answer: response.answer ?? null,
                results: (response.results ?? []).map((item) => ({
                  title: item.title,
                  url: item.url,
                  content: item.content,
                  score: item.score,
                })),
              },
              null,
              2,
            ),
          },
        ],
        structuredContent: {
          query,
          answer: response.answer ?? null,
          results: response.results ?? [],
        },
      };
    },
  );

  return server;
}

app.all("/mcp", async (req, res) => {
  if (req.method !== "POST") {
    res.status(405).json({
      jsonrpc: "2.0",
      error: { code: -32000, message: "Method not allowed. Use POST /mcp." },
      id: null,
    });
    return;
  }

  const transport = new StreamableHTTPServerTransport({
    sessionIdGenerator: undefined,
  });
  const server = createMcpServer();

  try {
    await server.connect(transport);
    await transport.handleRequest(req, res, req.body);
  } catch (error) {
    console.error("MCP request handling failed:", error);
    if (!res.headersSent) {
      res.status(500).json({
        jsonrpc: "2.0",
        error: { code: -32603, message: "Internal server error" },
        id: null,
      });
    }
  } finally {
    res.on("close", async () => {
      await transport.close();
      await server.close();
    });
  }
});

app.get("/health", (_req, res) => {
  res.json({
    ok: true,
    transport: "streamable-http",
    endpoint: "/mcp",
    hasTavilyKey: Boolean(TAVILY_API_KEY),
  });
});

app.listen(PORT, () => {
  console.log(`MCP Streamable HTTP server listening on http://localhost:${PORT}/mcp`);
});
