import { rgbToValue, formatInspectorValue } from "./utils.js";

export function createInspector(map) {
  const tooltip = document.getElementById("inspector-tooltip");
  const crosshair = document.getElementById("crosshair");
  const canvas = document.createElement("canvas");
  const ctx = canvas.getContext("2d", { willReadFrequently: true });

  let currentBounds = null;
  let imageReady = false;
  let legendMeta = { variable: "ir", stops: [], vmin: 200, vmax: 270 };

  function hide() {
    tooltip.classList.add("hidden");
    crosshair.classList.add("hidden");
  }

  function setLegendMeta(meta) {
    legendMeta = meta;
    const title = document.getElementById("legend-title");
    const labels = {
      ir: "Brightness Temp (K)",
      temp: "2 m Temp (°C)",
      precip: "Precipitation (mm)",
      wind: "Wind Speed (m/s)",
    };
    if (title) title.textContent = labels[meta.variable] || meta.variable;
  }

  function latLngToPixel(latlng, bounds) {
    const x = ((latlng.lng - bounds.west) / (bounds.east - bounds.west)) * canvas.width;
    const y = ((bounds.north - latlng.lat) / (bounds.north - bounds.south)) * canvas.height;
    return { x: Math.floor(x), y: Math.floor(y) };
  }

  async function loadImage(url) {
    imageReady = false;
    return new Promise((resolve, reject) => {
      const img = new Image();
      img.crossOrigin = "anonymous";
      img.onload = () => {
        canvas.width = img.naturalWidth;
        canvas.height = img.naturalHeight;
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        ctx.drawImage(img, 0, 0);
        imageReady = true;
        resolve();
      };
      img.onerror = reject;
      img.src = url;
    });
  }

  function setBounds(bounds) {
    currentBounds = bounds;
  }

  function onMouseMove(e) {
    if (!currentBounds || !imageReady) {
      hide();
      return;
    }

    const latlng = e.latlng;
    if (
      latlng.lat < currentBounds.south ||
      latlng.lat > currentBounds.north ||
      latlng.lng < currentBounds.west ||
      latlng.lng > currentBounds.east
    ) {
      hide();
      return;
    }

    const { x, y } = latLngToPixel(latlng, currentBounds);
    const pixel = ctx.getImageData(x, y, 1, 1).data;
    const value = rgbToValue(
      pixel[0], pixel[1], pixel[2], pixel[3],
      legendMeta.stops, legendMeta.vmin, legendMeta.vmax,
    );

    const point = map.latLngToContainerPoint(latlng);
    crosshair.style.left = `${point.x}px`;
    crosshair.style.top = `${point.y}px`;
    crosshair.classList.remove("hidden");

    const formatted = formatInspectorValue(value, legendMeta.variable);
    tooltip.querySelector(".inspector-latlon").textContent =
      `${latlng.lat.toFixed(2)}°N, ${latlng.lng.toFixed(2)}°E`;
    tooltip.querySelector(".inspector-temp").textContent = formatted.primary;
    tooltip.querySelector(".inspector-category").textContent = formatted.category;

    tooltip.style.left = `${Math.min(point.x + 16, window.innerWidth - 240)}px`;
    tooltip.style.top = `${Math.max(point.y - 80, 70)}px`;
    tooltip.classList.remove("hidden");
  }

  map.on("mousemove", onMouseMove);
  map.on("mouseout", hide);

  return { loadImage, setBounds, setLegendMeta, hide };
}
