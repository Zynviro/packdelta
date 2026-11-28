const element = id => document.getElementById(id);
const inputs = ["before", "after"].map(element);
const button = element("compare");
const statusLine = element("status");
const frame = document.querySelector("iframe");
const save = element("save");
const worker = new Worker("worker.js");
let ready = false;
let reportUrl;

function updateButton() {
  button.disabled = !ready || inputs.some(input => !input.files.length);
}

function clearReport() {
  if (reportUrl) URL.revokeObjectURL(reportUrl);
  reportUrl = undefined;
  save.removeAttribute("href");
  save.hidden = true;
  frame.hidden = true;
  frame.removeAttribute("srcdoc");
}

for (const input of inputs) {
  input.onchange = () => {
    clearReport();
    if (ready) statusLine.textContent = "Select both folders and compare them.";
    updateButton();
  };
}

worker.onerror = () => {
  ready = false;
  statusLine.textContent = "Engine stopped. Reload this page or try the CLI.";
  updateButton();
};

worker.onmessage = ({data}) => {
  if (data.html) {
    reportUrl = URL.createObjectURL(new Blob([data.html], {type: "text/html"}));
    frame.srcdoc = data.html;
    frame.hidden = false;
    save.href = reportUrl;
    save.hidden = false;
  }
  for (const input of inputs) input.disabled = false;
  ready = !data.fatal;
  statusLine.textContent = data.message;
  updateButton();
};

button.onclick = () => {
  ready = false;
  updateButton();
  clearReport();
  for (const input of inputs) input.disabled = true;
  statusLine.textContent = "Reading the selected folders locally…";
  worker.postMessage(inputs.map(input => Array.from(input.files, file => ({
    file, relative: file.webkitRelativePath
  }))));
};
