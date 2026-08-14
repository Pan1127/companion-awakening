const { contextBridge, ipcRenderer } = require("electron");

const prefix = "--resume-input-config=";
const encoded = process.argv.find((arg) => arg.startsWith(prefix));
let config = {};
if (encoded) {
  try {
    config = JSON.parse(Buffer.from(encoded.slice(prefix.length), "base64url").toString("utf8"));
  } catch (err) {
    console.error("Clawd: invalid resume input configuration:", err);
  }
}

contextBridge.exposeInMainWorld("resumeInput", {
  getConfig: () => ({ ...config }),
  submit: (value) => ipcRenderer.send("resume-input:result", value),
});
