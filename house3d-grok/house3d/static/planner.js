window.renderBlueprint = function renderBlueprint(canvas, plan) {
  const ctx = canvas.getContext("2d");
  const rect = canvas.getBoundingClientRect();
  canvas.width = Math.max(1, Math.floor(rect.width));
  canvas.height = Math.max(1, Math.floor(rect.height));

  ctx.fillStyle = "#081a38";
  ctx.fillRect(0, 0, canvas.width, canvas.height);

  const plot = plan.plot || { width_ft: 30, depth_ft: 50, road_facing: "East" };
  const floors = plan.floors || [];
  const scale = Math.min((canvas.width - 140) / plot.width_ft, (canvas.height - 140) / (plot.depth_ft * Math.max(1, floors.length)));

  let offsetY = 50;
  floors.forEach((floor) => {
    const startX = (canvas.width - plot.width_ft * scale) / 2;
    ctx.strokeStyle = "#38bdf8";
    ctx.lineWidth = 2;
    ctx.strokeRect(startX, offsetY, plot.width_ft * scale, plot.depth_ft * scale);

    ctx.fillStyle = "#e2e8f0";
    ctx.font = "600 13px system-ui";
    ctx.fillText(`${floor.name} (Road: ${plot.road_facing})`, startX, offsetY - 8);

    (floor.rooms || []).forEach((room) => {
      const rx = startX + (room.x_ft || 0) * scale;
      const ry = offsetY + (room.y_ft || 0) * scale;
      const rw = (room.width_ft || 10) * scale;
      const rh = (room.depth_ft || 10) * scale;
      ctx.strokeStyle = "#fbbf24";
      ctx.strokeRect(rx, ry, rw, rh);
      ctx.fillStyle = "#fde68a";
      ctx.font = "11px system-ui";
      ctx.fillText(`${room.name} (${room.width_ft}x${room.depth_ft})`, rx + 6, ry + 16);
    });

    offsetY += plot.depth_ft * scale + 45;
  });
};
