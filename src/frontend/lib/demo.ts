import type { AgentOutput, Visualization } from "@/lib/types";

export function makeDemoAgentOutput({
  userQuery
}: {
  userQuery: string;
}): AgentOutput {
  void userQuery;
  const visualizations: Visualization[] = [
    {
      kind: "concept_map",
      title: "Key ideas and how they relate",
      nodes: [
        { id: "loss", label: "Loss" },
        { id: "params", label: "Parameters" },
        { id: "forward", label: "Forward pass" },
        { id: "grad", label: "Gradient" },
        { id: "update", label: "Update step" }
      ],
      edges: [
        { from: "params", to: "forward", label: "used by" },
        { from: "forward", to: "loss", label: "produces" },
        { from: "loss", to: "grad", label: "differentiate" },
        { from: "grad", to: "update", label: "drives" },
        { from: "update", to: "params", label: "changes" }
      ]
    },
    {
      kind: "block_diagram",
      title: "Training loop (block diagram)",
      blocks: [
        {
          id: "data",
          title: "Data batch",
          bullets: ["inputs (x)", "targets (y)"]
        },
        { id: "model", title: "Model f(x; θ)", bullets: ["forward pass"] },
        { id: "loss", title: "Loss L", bullets: ["scalar objective"] },
        { id: "backward", title: "Backprop", bullets: ["∂L/∂θ"] },
        { id: "opt", title: "Optimizer", bullets: ["θ ← θ − η∂L/∂θ"] }
      ],
      connections: [
        { from: "data", to: "model" },
        { from: "model", to: "loss" },
        { from: "loss", to: "backward" },
        { from: "backward", to: "opt" },
        { from: "opt", to: "model", label: "new θ" }
      ]
    }
  ];

  return {
    contractVersion: "1.0",
    summary: "A structured answer with diagrams + citations you can click.",
    sections: [
      {
        id: "answer",
        heading: "Answer",
        content:
          "Backpropagation is an efficient way to compute how each parameter in a model contributes to the final error. Intuitively: do a forward pass to get a prediction and a loss; then flow 'credit/blame' backward through the computation graph using the chain rule, producing gradients that tell you how to nudge parameters to reduce the loss."
      },
      {
        id: "structure",
        heading: "Structure (Output Contract)",
        content:
          "This UI expects agent outputs as JSON with: sections, visualizations, citations, and follow-up questions. That makes responses easy to render, narrate, and cite."
      },
      {
        id: "how-to",
        heading: "How to use this response",
        content:
          "1) Read the short Answer section. 2) Inspect the diagrams to form a mental model. 3) Open the citations to verify claims or revisit the exact lecture moment. 4) Pick a follow-up question to deepen understanding."
      }
    ],
    visualizations,
    citations: [
      {
        id: "lec-1",
        kind: "lecture",
        title: "Neural Networks: Backpropagation (timestamped)",
        url: "https://www.youtube.com/watch?v=Ilg3gGewQ5U&t=754s",
        locator: "12:34"
      },
      {
        id: "paper-1",
        kind: "paper",
        title: "Rumelhart, Hinton, Williams (1986) — Learning representations",
        url: "https://doi.org/10.1038/323533a0",
        locator: "abstract"
      }
    ],
    followUpQuestions: [
      "Can you derive the chain rule on a tiny 2-layer network?",
      "What’s the difference between backprop and gradient descent?",
      "Show a numeric example of one gradient step."
    ]
  };
}

