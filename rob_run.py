"""Publica no Discord os anúncios novos do ROB RUN na Steam (uma verificação por execução)."""
import html
import json
import os
import re
import time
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
    return texto


def dividir(texto, limite=4000):
    """Parte o texto em blocos, de preferência no fim de uma linha."""
    partes = []
    while len(texto) > limite:
        corte = texto.rfind("\n", 0, limite)
        if corte <= 0:
            corte = texto.rfind(" ", 0, limite)
        if corte <= 0:
            corte = limite
        partes.append(texto[:corte].rstrip())
        texto = texto[corte:].lstrip()
    partes.append(texto)
    return partes


def enviar(corpo):
    corpo["allowed_mentions"] = {"parse": []}
    pedido = urllib.request.Request(
        WEBHOOK, data=json.dumps(corpo).encode(),
        headers={**AGENTE, "Content-Type": "application/json"})
    urllib.request.urlopen(pedido, timeout=20).close()
    time.sleep(1)  # evita o limite de mensagens do Discord


def publicar(noticia):
    for i, parte in enumerate(dividir(limpar(noticia["contents"]))):
        embed = {"description": parte, "color": 0xF5A623}
        corpo = {"embeds": [embed]}
        if i == 0:
            corpo["content"] = "🚨 **Novo update do ROB RUN!**"
            embed["title"] = noticia["title"][:256]
            embed["url"] = noticia["url"].replace(" ", "%20")
        enviar(corpo)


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
