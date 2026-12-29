# Sonic Archive – HA 0.2.2 · Установка

[Linux / Raspberry Pi](INSTALL.ru.md) · [SMB / NFS](CONFIGURATION.ru.md) · [Sonic Archive](GUIDE.ru.md)

## 1. Хранилище

Используйте встроенный каталог music или сначала подключите SMB/NFS на сервере только для чтения. Команды и хранение пароля описаны в руководстве по настройке ниже. Проверьте монтирование и чтение файла от имени пользователя службы. Для внешней библиотеки добавьте следующий параметр при первой установке. Папку Audiobooks разместите в выбранном корне. Копировать музыку в HA не нужно.

```sh
findmnt -T /mnt/sonic-music
ls -ld /mnt/sonic-music
# install.py … --archive /mnt/sonic-music
```

## 2. Tailscale · VPN по желанию

В Linux скачайте и проверьте официальный сценарий перед запуском. Перейдите по ссылке авторизации. Подключите хост HA и телефон к той же сети Tailscale. Разрешите TCP 8787 только нужным клиентам. Полученный IPv4 сервера укажите в --host и --url-host при установке. Проверьте доступ с хоста HA. Не пробрасывайте порты в интернет.

```sh
curl -fsSLo tailscale-install.sh https://tailscale.com/install.sh
less tailscale-install.sh
sudo sh tailscale-install.sh
sudo tailscale up
tailscale ip -4
tailscale status
```

[Tailscale Linux](https://tailscale.com/kb/1031/install-linux) · [Access](https://tailscale.com/kb/1018/acls)

## 3. API v1

В профилях создайте обычного пользователя HomeAssistant. Сохраните копию instance.json, добавьте на верхнем уровне api_v1 со значением true, сохранив остальные поля. Перезапустите службу. Выпустите токен в приватном терминале, убрав ненужные разрешения.

```sh
cd "$HOME/sonic-archive-app"
cp -n instance.json instance.json.pre-ha
nano instance.json  # "api_v1": true
python3 -m json.tool instance.json >/dev/null && systemctl --user restart sonic-archive.service
python3 server/api_v1.py data issue HomeAssistant 90 library stream covers playlists audiobooks favorites history
```

## 4. Home Assistant Container

Распакуйте ZIP в каталог конфигурации HA. Перезапустите HA. Откройте Настройки → Устройства и службы → Добавить интеграцию → Sonic Archive. Укажите имя, базовый URL и токен. HTTP разрешён только для loopback и IPv4 Tailscale, иначе нужен доверенный HTTPS. В режиме host на одном сервере доступен loopback, если Sonic его слушает.

```sh
# /config → custom_components/sonic_archive/manifest.json
unzip sonic-archive-ha-0.2.2.zip -d /path/to/ha-config
docker restart homeassistant
```

`http://127.0.0.1:8787` · `http://100.x.y.z:8787` · `https://music.example.org`

Выберите разрешённые плееры и основной выход. Убедитесь, что колонке доступен внутренний URL HA. Выберите полное, простое или своё меню и отметьте разделы. Авто использует язык HA, вручную доступны EN/PL/UK/RU. Для остальных языков используется английский. Кнопки + и ♥ сохраняют личные списки HA. Списки Sonic доступны только для чтения, у новой учётной записи они пусты. Не включайте общий доступ к личным плейлистам.

![Sonic Archive](screenshots/menu.png)

![Home Assistant](screenshots/ha.png)

## 5. HTTP 401 / 403

401 — обновите токен и повторите авторизацию, 403 — проверьте права. Срок 1–90 дней. После проверки отзовите старый ключ по ID. Перед обновлением сохраните /config и замените только каталог компонента. Для отката верните прежний каталог, перезапустите HA и отзовите ненужные токены.

```sh
python3 server/api_v1.py data list
# python3 server/api_v1.py data revoke TOKEN_ID
```
