const REPO_FILE_LIMIT = 25 * 1024 * 1024;
export function validateRepoPath(value) {
  if (typeof value !== "string") throw new TypeError("Path must be a string.");
  const path=value.trim().replace(/^\/+|\/+$/g,"");
  if (!path) return "";
  if (path.includes("\\") || path.includes("\0")) throw new Error("Path contains a forbidden character.");
  for (const segment of path.split("/")) {
    if (!segment || segment==="." || segment===".." || segment.includes(":")) throw new Error("Path contains an unsafe segment.");
    let decoded=segment;
    try { decoded=decodeURIComponent(segment); } catch { throw new Error("Path contains invalid URL encoding."); }
    if (decoded==="." || decoded===".." || decoded.includes("/") || decoded.includes("\\")) throw new Error("Path contains encoded traversal.");
  }
  return path;
}
export function buildRepoPath(directory,relativeName) {
  const left=validateRepoPath(directory),right=validateRepoPath(relativeName);
  if(!right) throw new Error("A file name is required.");
  return [left,right].filter(Boolean).join("/");
}
export function isSensitiveFilePath(path) {
  const normalized=String(path).replace(/\\/g,"/").toLowerCase(),base=normalized.split("/").pop()||"";
  return base===".env" || base.startsWith(".env.") || [".npmrc",".pypirc",".netrc","id_rsa","id_ed25519","credentials","credentials.json"].includes(base) || /\.(pem|key|p12|pfx|keystore|jks)$/i.test(base);
}
export function toBase64(bytes) {
  if(!(bytes instanceof Uint8Array)) throw new TypeError("Expected Uint8Array.");
  let binary="";
  for(let offset=0;offset<bytes.length;offset+=0x8000) binary+=String.fromCharCode(...bytes.subarray(offset,Math.min(offset+0x8000,bytes.length)));
  return btoa(binary);
}
export function assertRepositoryUploadSize(size) {
  if(!Number.isSafeInteger(size)||size<0) throw new Error("Invalid file size.");
  if(size>REPO_FILE_LIMIT) throw new Error("Файл больше 25 MiB. Выбери draft Release assets или Git LFS.");
  return true;
}
export function formatBytes(size) {
  if(!Number.isFinite(size)||size<0) return "—";
  if(size<1024) return size+" B";
  if(size<1048576) return (size/1024).toFixed(1)+" KB";
  return (size/1048576).toFixed(1)+" MB";
}
export function encodePathForApi(path) { return validateRepoPath(path).split("/").map(encodeURIComponent).join("/"); }
export const REPOSITORY_UPLOAD_LIMIT=REPO_FILE_LIMIT;