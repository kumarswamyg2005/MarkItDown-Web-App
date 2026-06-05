const form = document.querySelector("#convertForm");
const input = document.querySelector("#pdfInput");
const dropZone = document.querySelector("#dropZone");
const dropTitle = document.querySelector("#dropTitle");
const dropMeta = document.querySelector("#dropMeta");
const convertButton = document.querySelector("#convertButton");
const output = document.querySelector("#markdownOutput");
const copyButton = document.querySelector("#copyButton");
const downloadButton = document.querySelector("#downloadButton");
const resultStrip = document.querySelector("#resultStrip");
const savedName = document.querySelector("#savedName");
const sizeLabel = document.querySelector("#sizeLabel");
const serverStatus = document.querySelector("#serverStatus");

let latestMarkdown = "";
let latestOutputName = "document.md";
let selectedFile = null;

function formatBytes(bytes) {
  if (!bytes) return "0 B";
  const units = ["B", "KB", "MB"];
  let size = bytes;
  let unitIndex = 0;

  while (size >= 1024 && unitIndex < units.length - 1) {
    size /= 1024;
    unitIndex += 1;
  }

  return `${size.toFixed(size >= 10 || unitIndex === 0 ? 0 : 1)} ${units[unitIndex]}`;
}

function setBusy(isBusy) {
  convertButton.disabled = isBusy || !selectedFile;
  input.disabled = isBusy;
  convertButton.textContent = isBusy ? "Converting..." : "Convert";
  serverStatus.textContent = isBusy ? "Working" : "Ready";
}

function setMessage(message, isError = false) {
  dropMeta.textContent = message;
  dropZone.classList.toggle("has-error", isError);
}

function updateSelectedFile() {
  const file = input.files[0];
  selectedFile = file || null;
  convertButton.disabled = !file;
  output.placeholder = file ? "Ready to convert." : "Converted Markdown appears here.";

  if (!file) {
    dropTitle.textContent = "Choose a PDF";
    setMessage("No file selected");
    return;
  }

  dropTitle.textContent = file.name;
  setMessage(`${formatBytes(file.size)} selected`);
}

function setResult(data) {
  latestMarkdown = data.markdown || "";
  latestOutputName = data.outputFilename || "document.md";
  output.value = latestMarkdown;
  copyButton.disabled = !latestMarkdown;
  downloadButton.disabled = !latestMarkdown;
  resultStrip.hidden = false;
  savedName.textContent = latestOutputName;
  sizeLabel.textContent = formatBytes(data.bytes);
  setMessage(data.savedPath);
}

input.addEventListener("change", updateSelectedFile);

dropZone.addEventListener("dragover", (event) => {
  event.preventDefault();
  dropZone.classList.add("is-dragging");
});

dropZone.addEventListener("dragleave", () => {
  dropZone.classList.remove("is-dragging");
});

dropZone.addEventListener("drop", (event) => {
  event.preventDefault();
  dropZone.classList.remove("is-dragging");

  const file = event.dataTransfer.files[0];
  if (!file) return;

  selectedFile = file;
  convertButton.disabled = false;
  output.placeholder = "Ready to convert.";
  dropTitle.textContent = file.name;
  setMessage(`${formatBytes(file.size)} selected`);
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  const file = selectedFile;
  if (!file) {
    setMessage("Choose a PDF first.", true);
    return;
  }

  if (!file.name.toLowerCase().endsWith(".pdf")) {
    setMessage("Only PDF files are accepted.", true);
    return;
  }

  const formData = new FormData();
  formData.append("pdf", file);
  setBusy(true);
  setMessage("Uploading PDF...");

  try {
    const response = await fetch("/convert", {
      method: "POST",
      body: formData,
    });

    const contentType = response.headers.get("content-type") || "";
    const data = contentType.includes("application/json")
      ? await response.json()
      : { error: await response.text() };

    if (!response.ok) {
      throw new Error(data.error || "Conversion failed.");
    }

    setResult(data);
  } catch (error) {
    setMessage(error.message, true);
    serverStatus.textContent = "Error";
  } finally {
    setBusy(false);
  }
});

copyButton.addEventListener("click", async () => {
  if (!latestMarkdown) return;

  await navigator.clipboard.writeText(latestMarkdown);
  copyButton.textContent = "Copied";
  setTimeout(() => {
    copyButton.textContent = "Copy";
  }, 1400);
});

downloadButton.addEventListener("click", () => {
  if (!latestMarkdown) return;

  const blob = new Blob([latestMarkdown], { type: "text/markdown;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = latestOutputName;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
});
