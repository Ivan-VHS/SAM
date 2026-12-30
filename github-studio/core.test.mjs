import test from "node:test";
import assert from "node:assert/strict";
import {validateRepoPath,buildRepoPath,isSensitiveFilePath,toBase64,assertRepositoryUploadSize,formatBytes,encodePathForApi,REPOSITORY_UPLOAD_LIMIT} from "./core.mjs";
test("safe paths normalize and encode",()=>{assert.equal(validateRepoPath("/assets/icons/"),"assets/icons");assert.equal(buildRepoPath("assets","icons/logo.svg"),"assets/icons/logo.svg");assert.equal(encodePathForApi("assets/my icon/logo.svg"),"assets/my%20icon/logo.svg");});
test("unsafe paths fail closed",()=>{for(const path of ["../secret.txt","assets/../../secret","C:/secret","assets/%2e%2e/secret","assets/%2Fsecret","a\\b"])assert.throws(()=>validateRepoPath(path));});
test("credential-like names are blocked",()=>{for(const path of [".env","config/.env.production","id_rsa","certs/app.pem","keys/release.p12",".npmrc"])assert.equal(isSensitiveFilePath(path),true);assert.equal(isSensitiveFilePath("assets/readme.md"),false);});
test("base64 preserves binary bytes",()=>{assert.equal(toBase64(new Uint8Array([0,1,2,253,254,255])),"AAEC/f7/");assert.equal(toBase64(new Uint8Array()),"");});
test("repository uploads respect the conservative size cap",()=>{assert.equal(assertRepositoryUploadSize(REPOSITORY_UPLOAD_LIMIT),true);assert.throws(()=>assertRepositoryUploadSize(REPOSITORY_UPLOAD_LIMIT+1),/Release assets/);});
test("human-readable sizes",()=>{assert.equal(formatBytes(512),"512 B");assert.equal(formatBytes(1024),"1.0 KB");assert.equal(formatBytes(1048576),"1.0 MB");});