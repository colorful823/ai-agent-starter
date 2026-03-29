import dotenv from "dotenv";
import { MultiServerMCPClient } from "@langchain/mcp-adapters";
import { createAgent } from "langchain";
import { ChatOpenAI } from "@langchain/openai";
import { AIMessage } from "@langchain/core/messages";
import { fakeModel } from "@langchain/core/testing";

dotenv.config();

const MCP_SERVER_URL = process.env.MCP_SERVER_URL || "http://localhost:3000/mcp";
const OPENAI_MODEL = process.env.OPENAI_MODEL || "gpt-4o-mini";
const userPrompt =
  process.argv.slice(2).join(" ").trim() ||
  "Search the latest OpenAI news and return top 3 links with short summaries.";

async function main() {
  const client = new MultiServerMCPClient({
    mcpServers: {
      web_search_server: {
        transport: "http",
        url: MCP_SERVER_URL,
        automaticSSEFallback: false,
      },
    },
    throwOnLoadError: true,
    onConnectionError: "throw",
    useStandardContentBlocks: true,
  });

  try {
    const tools = await client.getTools();
    if (!tools.length) {
      throw new Error("No MCP tools loaded from server.");
    }

    const usingOpenAI = Boolean(process.env.OPENAI_API_KEY);
    const llm = usingOpenAI
      ? new ChatOpenAI({
          model: OPENAI_MODEL,
          temperature: 0,
        })
      : fakeModel()
          .respondWithTools([
            {
              name: "search_web",
              args: {
                query: userPrompt,
                max_results: 3,
                search_depth: "basic",
              },
            },
          ])
          .respond(
            new AIMessage(
              "Tool call completed. I have returned the latest web search results.",
            ),
          );

    if (!usingOpenAI) {
      console.log(
        "OPENAI_API_KEY is not set. Running deterministic agent test model for tool-calling validation.",
      );
    }

    const agent = createAgent({
      model: llm,
      tools,
      prompt:
        "Use the search_web tool when web information is needed. Return concise, source-based results.",
    });

    const result = await agent.invoke({
      messages: [{ role: "user", content: userPrompt }],
    });

    const messages = result.messages ?? [];
    const toolMessages = messages.filter((msg) => msg?.type === "tool");
    const finalAiMessage = [...messages].reverse().find((msg) => msg?.type === "ai");

    console.log(`Connected to MCP via Streamable HTTP: ${MCP_SERVER_URL}`);
    console.log(`Loaded tools: ${tools.map((t) => t.name).join(", ")}`);
    console.log(`Tool calls executed: ${toolMessages.length}`);

    if (toolMessages.length > 0) {
      const latestToolOutput = toolMessages[toolMessages.length - 1].content;
      console.log("Latest tool output:");
      console.log(
        typeof latestToolOutput === "string"
          ? latestToolOutput
          : JSON.stringify(latestToolOutput, null, 2),
      );
    }

    if (finalAiMessage) {
      console.log("Agent final response:");
      console.log(
        typeof finalAiMessage.content === "string"
          ? finalAiMessage.content
          : JSON.stringify(finalAiMessage.content, null, 2),
      );
    }
  } finally {
    await client.close();
  }
}

main().catch((error) => {
  console.error("Client/agent test failed:", error);
  process.exit(1);
});
