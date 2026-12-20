# Sonic Archive 0.2.0 · Linux

**English** — Build from a clean source checkout into a new directory. Check the digest, version, notices and file list. Keep account data, media, private configuration and development files out of the package. Verify installation and recovery separately.

**Polski** — Buduj z czystych źródeł do nowego katalogu. Sprawdź sumę, wersję, licencje i listę plików. Nie dołączaj kont, multimediów, prywatnej konfiguracji ani plików roboczych. Osobno sprawdź instalację i odzyskiwanie.

**Русский** — Собирайте из чистых исходников в новый каталог. Сверьте сумму, версию, лицензии и состав. Не включайте аккаунты, музыку, частные настройки и рабочие материалы. Отдельно проверьте установку и восстановление.

**Українська** — Збирайте з чистих джерел у новий каталог. Звірте суму, версію, ліцензії та склад. Не додавайте облікові записи, музику, приватні налаштування й робочі матеріали. Окремо перевірте встановлення та відновлення.

```sh
python3 -B scripts/sync_help.py --check
python3 -B scripts/build_release.py --output ../sonic-release
(cd ../sonic-release && sha256sum -c sonic-archive-0.2.0.tar.gz.sha256)
```

[0.2.0](../RELEASE_NOTES.md) · [EN / PL / RU / UK](CONFIGURATION.md)
