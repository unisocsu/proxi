function setProxy(host, port) {
  return new Promise((resolve, reject) => {
    chrome.proxy.settings.set({
      value: {
        mode: "fixed_servers",
        rules: {
          singleProxy: {
            scheme: "http",
            host,
            port
          },
          bypassList: ["localhost", "127.0.0.1", "[::1]"]
        }
      },
      scope: "regular"
    }, () => {
      const error = chrome.runtime.lastError;
      if (error) reject(new Error(error.message));
      else resolve();
    });
  });
}

function clearProxy() {
  return new Promise((resolve, reject) => {
    chrome.proxy.settings.clear({ scope: "regular" }, () => {
      const error = chrome.runtime.lastError;
      if (error) reject(new Error(error.message));
      else resolve();
    });
  });
}

function getProxyStatus() {
  return new Promise((resolve) => {
    chrome.proxy.settings.get({ incognito: false }, (details) => {
      const value = details && details.value;
      resolve({
        enabled: Boolean(value && value.mode === "fixed_servers")
      });
    });
  });
}

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (!message || typeof message.type !== "string") return false;

  if (message.type === "ENABLE_PROXY") {
    const host = String(message.host || "");
    const port = Number(message.port);
    if (!/^[a-zA-Z0-9.-]{1,253}$/.test(host) ||
        !Number.isInteger(port) || port < 1 || port > 65535) {
      sendResponse({ ok: false, error: "Invalid proxy host or port." });
      return false;
    }

    setProxy(host, port)
      .then(() => sendResponse({ ok: true }))
      .catch((error) => sendResponse({ ok: false, error: error.message }));
    return true;
  }

  if (message.type === "DISABLE_PROXY") {
    clearProxy()
      .then(() => sendResponse({ ok: true }))
      .catch((error) => sendResponse({ ok: false, error: error.message }));
    return true;
  }

  if (message.type === "GET_STATUS") {
    getProxyStatus().then(sendResponse);
    return true;
  }

  return false;
});
