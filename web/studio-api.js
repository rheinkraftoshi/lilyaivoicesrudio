// Shared by every studio page: element lookup, access key and authenticated fetch.
const $ = (id) => document.getElementById(id);
const authHeaders = () => ({ Authorization: "Bearer " + $("key").value.trim() });
const setStatus = (message) => { $("status").textContent = message; };
const saveKey = () => sessionStorage.setItem("studioKey", $("key").value.trim());

async function api(path, options = {}) {
  const response = await fetch(path, { ...options, headers: { ...authHeaders(), ...options.headers } });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail || "Request failed (" + response.status + ")");
  }
  return response;
}

$("key").value = sessionStorage.getItem("studioKey") || "";
