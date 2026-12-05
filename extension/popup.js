const form = document.getElementById("settings");
const hostInput = document.getElementById("host");
const portInput = document.getElementById("port");
const statusNode = document.getElementById("status");
const enableButton = document.getElementById("enable");
const disableButton = document.getElementById("disable");

function setStatus(message) {
  statusNode.textContent = message;
}

function validHost(host) {
  return /^[a-zA-Z0-9.-]+$/.test(host) &&
    host.length <= 253 &&
    !host.startsWith(".") &&
    !host.endsWith(".");
}

async function refresh() {
  const saved = await chrome.storage.local.get(["host", "port"]);
  if (saved.host) hostInput.value = saved.host;
  if (saved.port) portInput.value = saved.port;

  const state = await chrome.runtime.sendMessage({ type: "GET_STATUS" });
  setStatus(state && state.enabled ? "Proxy is enabled." : "Proxy is disabled.");
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const host = hostInput.value.trim();
  const port = Number(portInput.value);

  if (!validHost(host)) {
    setStatus("Enter a valid hostname (not a URL).");
    return;
  }
  if (!Number.isInteger(port) || port < 1 || port > 65535) {
    setStatus("Enter a port between 1 and 65535.");
    return;
  }

  enableButton.disabled = true;
  try {
    const result = await chrome.runtime.sendMessage({
      type: "ENABLE_PROXY",
      host,
      port
    });
    if (!result || !result.ok) throw new Error(result && result.error || "Could not enable proxy.");
    await chrome.storage.local.set({ host, port });
    setStatus("Proxy enabled for this browser profile.");
  } catch (error) {
    setStatus("Error: " + error.message);
  } finally {
    enableButton.disabled = false;
  }
});

disableButton.addEventListener("click", async () => {
  try {
    const result = await chrome.runtime.sendMessage({ type: "DISABLE_PROXY" });
    if (!result || !result.ok) throw new Error(result && result.error || "Could not disable proxy.");
    setStatus("Proxy disabled; browser proxy settings restored to their prior default behavior.");
  } catch (error) {
    setStatus("Error: " + error.message);
  }
});

refresh().catch((error) => setStatus("Could not load settings: " + error.message));
