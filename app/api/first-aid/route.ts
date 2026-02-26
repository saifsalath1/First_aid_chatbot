import { NextResponse } from "next/server";

export async function POST(req: Request) {
  const body = await req.json();

  const { text } = body;

  let assessment = "Situation unclear.";
  let steps: string[] = [];
  let escalate = true;

  if (text && text.toLowerCase().includes("bleed")) {
    assessment = "Possible bleeding detected.";
    steps = [
      "Apply firm pressure with a clean cloth.",
      "Do not remove embedded objects.",
      "Elevate the injured area if possible."
    ];
    escalate = true;
  } else {
    steps = [
      "Ensure the area is safe.",
      "Monitor the person closely."
    ];
  }

  return NextResponse.json({
    assessment,
    steps,
    escalate,
    note: escalate
      ? "Contact local emergency services if the condition is severe or worsens."
      : "Seek medical advice if symptoms persist."
  });
}

