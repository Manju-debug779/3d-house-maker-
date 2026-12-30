const promptEl = document.getElementById("prompt");
const btnEl = document.getElementById("generateBtn");
const statusEl = document.getElementById("status");
const estimateEl = document.getElementById("estimate");
const canvasEl = document.getElementById("blueprintCanvas");

function currentPlot() {
  return {
    width_ft: Number(document.getElementById("widthFt").value || 30),
    depth_ft: Number(document.getElementById("depthFt").value || 50),
    floors: Number(document.getElementById("floors").value || 2),
    bhk: Number(document.getElementById("bhk").value || 3),
    road_facing: document.getElementById("roadFacing").value,
    cost_per_sqft: Number(document.getElementById("costPerSqft").value || 2000),
  };
}

async function generatePlan() {
  const prompt = promptEl.value.trim();
  if (!prompt) return;

  btnEl.disabled = true;
  statusEl.className = "status";
  statusEl.textContent = "Generating with Grok...";

  try {
    const res = await fetch("/api/plan", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ prompt, plot: currentPlot() }),
    });
    const data = await res.json();
    if (!res.ok) {
      statusEl.textContent = data.error || "Request failed.";
      return;
    }

    window.renderBlueprint(canvasEl, data.plan);
    estimateEl.innerHTML = `
      <strong>Estimated Area:</strong> ${data.plan.estimated_area_sqft ?? "-"} sq ft<br />
      <strong>Estimated Cost:</strong> ₹${Number(data.plan.estimated_cost_inr || 0).toLocaleString("en-IN")}
    `;
    statusEl.className = "status ok";
    statusEl.textContent = data.warning ? `Fallback used: ${data.warning}` : "Plan generated.";
  } catch (err) {
    statusEl.textContent = String(err);
  } finally {
    btnEl.disabled = false;
  }
}

btnEl.addEventListener("click", generatePlan);
window.addEventListener("resize", () => {
  window.renderBlueprint(canvasEl, { plot: currentPlot(), floors: [] });
});
window.renderBlueprint(canvasEl, { plot: currentPlot(), floors: [] });
