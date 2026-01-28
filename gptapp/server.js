import { createServer } from "node:http";
import { readFileSync } from "node:fs";
import crypto from "node:crypto";
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StreamableHTTPServerTransport } from "@modelcontextprotocol/sdk/server/streamableHttp.js";
import { z } from "zod";
import OpenAI from "openai";
import Anthropic from "@anthropic-ai/sdk";
import dotenv from "dotenv";

dotenv.config();

const port = Number(process.env.PORT ?? 8787);
const MCP_PATH = process.env.MCP_PATH ?? "/mcp";

const openai =
  process.env.OPENAI_API_KEY?.trim()?.length > 0
    ? new OpenAI({ apiKey: process.env.OPENAI_API_KEY })
    : null;
const anthropic =
  process.env.ANTHROPIC_API_KEY?.trim()?.length > 0
    ? new Anthropic({ apiKey: process.env.ANTHROPIC_API_KEY })
    : null;

const plannerHtml = readFileSync(
  new URL("./public/planner-widget.html", import.meta.url),
  "utf8"
);

const promptTemplates = {
  discover: `Use the following data to generate a strategic summary based on PESTLE, SWOT, and Cynefin complexity model.

Business Description:
{business_idea}

PESTLE Data:
{pestle}

Competitors:
{competitors}

Stakeholders:
{stakeholders}

Signals:
{signals}

Generate:
1. A structured PESTLE summary
2. External SWOT analysis (formatted in a table)
3. Cynefin complexity classification with reasoning
4. Stakeholder power/interest matrix
5. Opportunity signal map`,
  define: `Based on the challenge and assumptions, define the strategic problem clearly. Surface leverage points and generate a draft Theory of Change and 3 initial OKRs.

Business Description:
{business_idea}

Core Challenge:
{challenge}

Key Assumptions:
{assumptions}

Goal Definition:
{goalDefinition}

Generate:
1. A clear Problem Reframing Statement
2. Theory of Change (input → output → outcome)
3. Draft OKRs (3 key results)
4. Tension summary + polarity mapping`,
  develop: `Map current and future business models. Generate two strategic prototypes (Three Horizons) and a 150-word narrative pitch aligned to stakeholder goals. Score ESG/EDI/SDG relevance and risk.

Business Description:
{business_idea}

Business Model:
{model}

Scenarios:
{scenarios}

ESG Tags:
{esgTags}

Risk Level:
{riskLevel}

Generate:
1. Business Model Canvas snapshot (formatted as a table)
2. Two strategic horizon outlines (Horizon 1: Now, Horizon 2: Next, Horizon 3: Future)
3. A compelling 150-word narrative pitch
4. ESG/EDI/SDG alignment score on a scale of 1-10
5. Strategic risk matrix identifying key risks and mitigations`,
  deliver: `Generate a full 90-day roadmap based on actions, owners, and risk data. Output OKRs, a pre-mortem risk index, and RAG status dashboard for each strategic domain.

Business Description:
{business_idea}

Actions:
{actions}

Owners:
{owners}

Risks:
{risks}

Feedback System:
{feedbackSystem}

Generate:
1. 90-Day Action Plan with timeline
2. OKRs (validated and prioritized)
3. Pre-Mortem Risk Index
4. RAG status dashboard setup
5. Feedback loop triggers and schedule`,
};

const phaseInputSchemas = {
  discover: z.object({
    business_idea: z.string().min(10),
    pestle: z.array(z.string()).min(1),
    competitors: z.array(z.string()).min(1),
    stakeholders: z.array(z.string()).min(1),
    signals: z.array(z.string()).min(1),
  }),
  define: z.object({
    business_idea: z.string().min(10),
    challenge: z.string().min(5),
    assumptions: z.array(z.string()).min(1),
    goalDefinition: z.string().min(5),
  }),
  develop: z.object({
    business_idea: z.string().min(10),
    model: z.string().min(5),
    scenarios: z.array(z.string()).min(1),
    esgTags: z.array(z.string()).min(1),
    riskLevel: z.string().min(3),
  }),
  deliver: z.object({
    business_idea: z.string().min(10),
    actions: z.array(z.string()).min(1),
    owners: z.array(z.string()).min(1),
    risks: z.array(z.string()).min(1),
    feedbackSystem: z.string().min(5),
  }),
};

const phasesOrder = ["discover", "define", "develop", "deliver"];
const sessions = new Map();

const buildPrompt = (phase, payload) => {
  const template = promptTemplates[phase];
  return template.replace(/\{(\w+)\}/g, (_, key) =>
    Array.isArray(payload[key])
      ? payload[key].join(", ")
      : payload[key] ?? `<missing ${key}>`
  );
};

const generateAI = async (phase, payload) => {
  const primary =
    (process.env.PRIMARY_MODEL_PROVIDER ?? "openai").toLowerCase();
  const providers =
    primary === "anthropic" ? ["anthropic", "openai"] : ["openai", "anthropic"];

  const systemPrompt =
    "You are a strategic planning copilot that returns concise, structured answers.";
  const userPrompt = buildPrompt(phase, payload);

  for (const provider of providers) {
    try {
      if (provider === "openai" && openai) {
        const completion = await openai.chat.completions.create({
          model: process.env.OPENAI_MODEL ?? process.env.MODEL ?? "gpt-4o-mini",
          messages: [
            { role: "system", content: systemPrompt },
            { role: "user", content: userPrompt },
          ],
        });
        const content = completion.choices[0]?.message?.content ?? "";
        return { source: "openai", output: content };
      }

      if (provider === "anthropic" && anthropic) {
        const completion = await anthropic.messages.create({
          model:
            process.env.ANTHROPIC_MODEL ??
            process.env.MODEL ??
            "claude-3-5-sonnet-latest",
          max_tokens: 800,
          system: systemPrompt,
          messages: [{ role: "user", content: userPrompt }],
        });
        const content =
          completion.content
            ?.map((part) => part?.text ?? part?.content ?? "")
            .join("\n")
            .trim() ?? "";
        return { source: "anthropic", output: content };
      }
    } catch (error) {
      console.error(`${provider} call failed`, error);
    }
  }

  return {
    source: "fallback",
    output: `AI generation skipped (no API key configured). Inputs captured for ${phase}.`,
  };
};

const formatResponse = (session, message) => ({
  content: message ? [{ type: "text", text: message }] : [],
  structuredContent: { session },
});

const ensureSession = (sessionId) => {
  const session = sessions.get(sessionId);
  if (!session) {
    throw new Error(`Session ${sessionId} was not found.`);
  }
  return session;
};

function createPlanningServer() {
  const server = new McpServer({
    name: "strategic-planning-app",
    version: "0.1.0",
  });

  server.registerResource(
    "planner-widget",
    "ui://widget/planner.html",
    {},
    async () => ({
      contents: [
        {
          uri: "ui://widget/planner.html",
          mimeType: "text/html+skybridge",
          text: plannerHtml,
          _meta: { "openai/widgetPrefersBorder": true },
        },
      ],
    })
  );

  server.registerTool(
    "start_session",
    {
      title: "Start a strategic planning session",
      description:
        "Initializes a session with the business context and sets the phase to discover.",
      inputSchema: z.object({
        business_idea: z.string().min(10),
        owner: z.string().optional(),
      }),
      _meta: {
        "openai/outputTemplate": "ui://widget/planner.html",
        "openai/toolInvocation/invoking": "Creating planning session",
        "openai/toolInvocation/invoked": "Planning session created",
      },
    },
    async (args) => {
      const businessIdea = args.business_idea.trim();
      const sessionId = `sess-${crypto.randomUUID()}`;
      const now = new Date().toISOString();
      const session = {
        id: sessionId,
        businessIdea,
        owner: args.owner ?? "chatgpt-user",
        createdAt: now,
        currentPhase: "discover",
        phases: {
          discover: { inputs: null, output: null },
          define: { inputs: null, output: null },
          develop: { inputs: null, output: null },
          deliver: { inputs: null, output: null },
        },
      };

      sessions.set(sessionId, session);
      return formatResponse(
        session,
        `Session ${sessionId} created. Begin with the Discover phase.`
      );
    }
  );

  for (const phase of phasesOrder) {
    server.registerTool(
      `run_${phase}`,
      {
        title: `Run the ${phase} phase`,
        description: `Validate inputs for ${phase}, generate AI output, and progress the workflow.`,
        inputSchema: phaseInputSchemas[phase].extend({
          session_id: z.string().min(4),
        }),
        _meta: {
          "openai/outputTemplate": "ui://widget/planner.html",
          "openai/toolInvocation/invoking": `Running ${phase} phase`,
          "openai/toolInvocation/invoked": `${phase} phase updated`,
        },
      },
      async (args) => {
        const session = ensureSession(args.session_id);
        const validated = phaseInputSchemas[phase].parse(args);
        const ai = await generateAI(phase, validated);

        session.phases[phase] = {
          inputs: validated,
          output: ai.output,
          source: ai.source,
          updatedAt: new Date().toISOString(),
        };

        const currentIndex = phasesOrder.indexOf(phase);
        session.currentPhase =
          currentIndex < phasesOrder.length - 1
            ? phasesOrder[currentIndex + 1]
            : "complete";

        return formatResponse(
          session,
          `Captured ${phase} inputs and generated guidance. Next phase: ${session.currentPhase}.`
        );
      }
    );
  }

  server.registerTool(
    "session_status",
    {
      title: "Get session status",
      description:
        "Returns the current session state and all phase outputs for rendering in the UI widget.",
      inputSchema: z.object({
        session_id: z.string().min(4),
      }),
      _meta: {
        "openai/outputTemplate": "ui://widget/planner.html",
        "openai/toolInvocation/invoking": "Fetching session status",
        "openai/toolInvocation/invoked": "Session state refreshed",
      },
    },
    async (args) => {
      const session = ensureSession(args.session_id);
      return formatResponse(session, "Latest session state loaded.");
    }
  );

  return server;
}

const httpServer = createServer(async (req, res) => {
  if (!req.url) {
    res.writeHead(400).end("Missing URL");
    return;
  }

  const url = new URL(req.url, `http://${req.headers.host ?? "localhost"}`);

  if (req.method === "OPTIONS" && url.pathname === MCP_PATH) {
    res.writeHead(204, {
      "Access-Control-Allow-Origin": "*",
      "Access-Control-Allow-Methods": "POST, GET, OPTIONS",
      "Access-Control-Allow-Headers": "content-type, mcp-session-id",
      "Access-Control-Expose-Headers": "Mcp-Session-Id",
    });
    res.end();
    return;
  }

  if (req.method === "GET" && url.pathname === "/") {
    res
      .writeHead(200, { "content-type": "text/plain" })
      .end("Strategic Planning MCP server");
    return;
  }

  const MCP_METHODS = new Set(["POST", "GET", "DELETE"]);
  if (url.pathname === MCP_PATH && req.method && MCP_METHODS.has(req.method)) {
    res.setHeader("Access-Control-Allow-Origin", "*");
    res.setHeader("Access-Control-Expose-Headers", "Mcp-Session-Id");

    const server = createPlanningServer();
    const transport = new StreamableHTTPServerTransport({
      sessionIdGenerator: undefined,
      enableJsonResponse: true,
    });

    res.on("close", () => {
      transport.close();
      server.close();
    });

    try {
      await server.connect(transport);
      await transport.handleRequest(req, res);
    } catch (error) {
      console.error("Error handling MCP request:", error);
      if (!res.headersSent) {
        res.writeHead(500).end("Internal server error");
      }
    }
    return;
  }

  res.writeHead(404).end("Not Found");
});

httpServer.listen(port, () => {
  console.log(
    `Strategic Planning MCP server listening on http://localhost:${port}${MCP_PATH}`
  );
});
