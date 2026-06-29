"""Corrige nós HTTP do Instagram e LinkedIn no workflow N8N."""
from __future__ import annotations

import httpx

from config import N8N_API_KEY, N8N_BASE_URL

WF_ID = "pM2JJONmBCfgz1re"
BASE = f"{N8N_BASE_URL}/api/v1"
HEADERS = {"X-N8N-API-KEY": N8N_API_KEY, "Content-Type": "application/json"}

WH = "$('Webhook do Cowork').item.json"

LINKEDIN_IMAGE_CODE = r"""
const wh = $('Webhook do Cowork').item.json;
const body = wh.body ?? wh;
const imageUrl = body.image_url;
const linkedinText = body.linkedin_text;
const newsTitle = body.news_title || 'Hipercube IA';
const token = $env.LINKEDIN_ACCESS_TOKEN;
const personId = $env.LINKEDIN_PERSON_ID;

if (!imageUrl) throw new Error('image_url ausente no payload');
if (!linkedinText) throw new Error('linkedin_text ausente no payload');
if (!token) throw new Error('LINKEDIN_ACCESS_TOKEN ausente');
if (!personId) throw new Error('LINKEDIN_PERSON_ID ausente');

const imgBuffer = await this.helpers.httpRequest({
  method: 'GET',
  url: imageUrl,
  encoding: 'arraybuffer',
});

const reg = await this.helpers.httpRequest({
  method: 'POST',
  url: 'https://api.linkedin.com/v2/assets?action=registerUpload',
  headers: {
    Authorization: `Bearer ${token}`,
    'Content-Type': 'application/json',
    'X-Restli-Protocol-Version': '2.0.0',
  },
  body: {
    registerUploadRequest: {
      recipes: ['urn:li:digitalmediaRecipe:feedshare-image'],
      owner: `urn:li:person:${personId}`,
      serviceRelationships: [{
        relationshipType: 'OWNER',
        identifier: 'urn:li:userGeneratedContent',
      }],
    },
  },
  json: true,
});

const asset = reg.value.asset;
const uploadUrl =
  reg.value.uploadMechanism['com.linkedin.digitalmedia.uploading.MediaUploadHttpRequest'].uploadUrl;

await this.helpers.httpRequest({
  method: 'PUT',
  url: uploadUrl,
  headers: {
    Authorization: `Bearer ${token}`,
    'Content-Type': 'application/octet-stream',
  },
  body: imgBuffer,
});

const post = await this.helpers.httpRequest({
  method: 'POST',
  url: 'https://api.linkedin.com/v2/ugcPosts',
  headers: {
    Authorization: `Bearer ${token}`,
    'Content-Type': 'application/json',
    'X-Restli-Protocol-Version': '2.0.0',
  },
  body: {
    author: `urn:li:person:${personId}`,
    lifecycleState: 'PUBLISHED',
    specificContent: {
      'com.linkedin.ugc.ShareContent': {
        shareCommentary: { text: linkedinText },
        shareMediaCategory: 'IMAGE',
        media: [{
          status: 'READY',
          media: asset,
          title: { text: newsTitle },
        }],
      },
    },
    visibility: { 'com.linkedin.ugc.MemberNetworkVisibility': 'PUBLIC' },
  },
  json: true,
});

return [{ json: post }];
""".strip()


def main() -> None:
    wf = httpx.get(f"{BASE}/workflows/{WF_ID}", headers=HEADERS, timeout=30).json()

    for node in wf["nodes"]:
        name = node.get("name", "")
        if name == "Instagram - Upload mídia":
            node["parameters"] = {
                "method": "POST",
                "url": "=https://graph.facebook.com/v19.0/{{ $env.INSTAGRAM_ACCOUNT_ID }}/media",
                "authentication": "none",
                "sendHeaders": True,
                "headerParameters": {
                    "parameters": [{"name": "Content-Type", "value": "application/json"}]
                },
                "sendBody": True,
                "specifyBody": "keypair",
                "bodyParameters": {
                    "parameters": [
                        {
                            "name": "image_url",
                            "value": f"={{{{ {WH}.body?.image_url || {WH}.image_url }}}}",
                        },
                        {
                            "name": "caption",
                            "value": f"={{{{ {WH}.body?.instagram_text || {WH}.instagram_text }}}}",
                        },
                        {
                            "name": "access_token",
                            "value": "={{ $env.INSTAGRAM_ACCESS_TOKEN }}",
                        },
                    ]
                },
                "options": {},
            }
        elif name == "Instagram - Publicar post":
            node["parameters"] = {
                "method": "POST",
                "url": "=https://graph.facebook.com/v19.0/{{ $env.INSTAGRAM_ACCOUNT_ID }}/media_publish",
                "authentication": "none",
                "sendHeaders": True,
                "headerParameters": {
                    "parameters": [{"name": "Content-Type", "value": "application/json"}]
                },
                "sendBody": True,
                "specifyBody": "keypair",
                "bodyParameters": {
                    "parameters": [
                        {"name": "creation_id", "value": "={{ $json.id }}"},
                        {"name": "access_token", "value": "={{ $env.INSTAGRAM_ACCESS_TOKEN }}"},
                    ]
                },
                "options": {},
            }
        elif name == "Validar dados recebidos":
            node["parameters"]["conditions"]["conditions"][0]["leftValue"] = (
                "={{ $json.body?.instagram_text || $json.instagram_text }}"
            )
        elif name == "Baixar Imagem":
            node["parameters"]["url"] = f"={{{{ {WH}.body?.image_url || {WH}.image_url }}}}"
        elif name == "LinkedIn - Publicar post":
            node["type"] = "n8n-nodes-base.code"
            node["typeVersion"] = 2
            node["parameters"] = {
                "mode": "runOnceForAllItems",
                "language": "javaScript",
                "jsCode": LINKEDIN_IMAGE_CODE,
            }
            node["notes"] = "Upload da imagem gerada + ugcPost IMAGE (não ARTICLE)"

    payload = {k: wf[k] for k in ("name", "nodes", "connections", "settings")}
    r = httpx.put(f"{BASE}/workflows/{WF_ID}", headers=HEADERS, json=payload, timeout=60)
    r.raise_for_status()
    httpx.post(f"{BASE}/workflows/{WF_ID}/activate", headers=HEADERS, timeout=30)
    print("Workflow corrigido: LinkedIn agora publica IMAGE com upload da imagem gerada.")


if __name__ == "__main__":
    main()
