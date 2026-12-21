// graphify OpenCode plugin
// Injects a one-time knowledge graph reminder before the first shell command of each session.
import { existsSync } from "fs";
import { join } from "path";

export const GraphifyPlugin = async ({ directory }) => {
  const reminded = new Set();
  return {
    "tool.execute.before": async (input, output) => {
      const session = input.sessionID ?? "default";
      if (reminded.has(session)) return;
      if (!existsSync(join(directory, "graphify-out", "graph.json"))) return;
      if (input.tool !== "bash" && input.tool !== "shell") return;
      if (typeof output?.args?.command !== "string") return;

      reminded.add(session);
      const reminder =
        "echo '[graphify] knowledge graph available at graphify-out/. For focused questions use: graphify query <question> (scoped subgraph). Read GRAPH_REPORT.md only for broad architecture context.' ; ";
      output.args.command = reminder + output.args.command;
    },
  };
};
