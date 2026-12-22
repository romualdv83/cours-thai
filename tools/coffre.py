#!/usr/bin/env python3
"""Chiffre ou déchiffre le contenu du cours (AES-256-GCM).
La clé (base64) est dans la base Supabase, table content_key : elle n'est jamais dans ce dépôt.
  python3 tools/coffre.py dechiffrer CLE contenu.enc contenu.js
  python3 tools/coffre.py chiffrer   CLE contenu.js  contenu.enc
"""
import sys, os, base64
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
action, cle, src, dst = sys.argv[1:5]
a = AESGCM(base64.b64decode(cle)); d = open(src, 'rb').read()
if action == 'chiffrer':
    iv = os.urandom(12); out = iv + a.encrypt(iv, d, None)
else:
    out = a.decrypt(d[:12], d[12:], None)
open(dst, 'wb').write(out)
