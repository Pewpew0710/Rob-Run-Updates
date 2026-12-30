"""Publica no Discord os anúncios novos do ROB RUN na Steam (uma verificação por execução)."""
import html
import json
import os
import re
import urllib.request
from pathlib import Path

WEBHOOK = os.environ["DISCORD_WEBHOOK"]
TESTE = os.environ.get("TESTE") == "true"
FICHEIRO = Path("vistos.json")
URL = ("https://api.steampowered.com/ISteamNews/GetNewsForApp/v2/"
       "?appid=4262460&count=10&maxlength=0&feeds=steam_community_announcements")
AGENTE = {"User-Agent": "BotRobRun/1.0"}


def limpar(texto):
    texto = re.sub(r"\[img[^\]]*\].*?\[/img\]", "", texto, flags=re.S | re.I)
    texto = re.sub(r"\{STEAM_CLAN_IMAGE\}\S+", "", texto)
    texto = texto.replace("[*]", "\n• ")
    texto = re.sub(r"\[/p\]|<br\s*/?>", "\n", texto, flags=re.I)
    texto = re.sub(r"\[/?[a-z0-9*]+[^\]]*\]|<[^>]+>", "", texto, flags=re.I)
    texto = re.sub(r"\n\s*\n+", "\n\n", html.unescape(texto)).strip()
    return texto if len(texto) <= 1000 else texto[:1000] + "…"


def publicar(noticia):
    corpo = {
        "content": "🚨 **Novo update do ROB RUN!**",
        "embeds": [{
            "title": noticia["title"][:256],
            "url": noticia["url"].replace(" ", "%20"),
            "description": limpar(noticia["contents"]),
            "color": 0xF5A623,
        }],
        "allowed_mentions": {"parse": []},
    }
    pedido = urllib.request.Request(
        WEBHOOK, data=json.dumps(corpo).encode(),
        headers={**AGENTE, "Content-Type": "application/json"})
    urllib.request.urlopen(pedido, timeout=20).close()


pedido = urllib.request.Request(URL, headers=AGENTE)
with urllib.request.urlopen(pedido, timeout=20) as resposta:
    noticias = json.load(resposta)["appnews"]["newsitems"]

primeira = not FICHEIRO.exists()
vistos = [n["gid"] for n in noticias] if primeira else json.loads(FICHEIRO.read_text())

if TESTE and noticias:
    publicar(noticias[0])

for noticia in reversed(noticias):
    if noticia["gid"] not in vistos:
        publicar(noticia)
        vistos.append(noticia["gid"])
        FICHEIRO.write_text(json.dumps(vistos[-200:]))

FICHEIRO.write_text(json.dumps(vistos[-200:]))
