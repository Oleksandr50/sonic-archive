# Sonic Archive – HA 0.2.2 · Встановлення

[Linux / Raspberry Pi](INSTALL.uk.md) · [SMB / NFS](CONFIGURATION.uk.md) · [Sonic Archive](GUIDE.uk.md)

## 1. Сховище

Використайте каталог music або спочатку змонтуйте SMB/NFS на сервері лише для читання. Команди й зберігання пароля описано в посібнику з налаштування нижче. Перевірте монтування та читання файлу від імені користувача служби. Для зовнішньої бібліотеки додайте наведений параметр під час першого встановлення. Розмістіть Audiobooks у вибраному корені. Не копіюйте музику до HA.

```sh
findmnt -T /mnt/sonic-music
ls -ld /mnt/sonic-music
# install.py … --archive /mnt/sonic-music
```

## 2. Tailscale · Необов’язковий VPN

У Linux завантажте й перевірте офіційний скрипт перед запуском. Відкрийте посилання авторизації. Підключіть хост HA та телефон до тієї ж мережі Tailscale. Дозвольте TCP 8787 лише потрібним клієнтам. Під час встановлення вкажіть отриману IPv4 сервера в --host та --url-host. Перевірте доступ із хоста HA. Не відкривайте порти в інтернет.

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

У профілях створіть звичайного користувача HomeAssistant. Збережіть копію instance.json і встановіть api_v1 у true на верхньому рівні, не змінюючи інших полів. Перезапустіть службу. Створіть токен у приватному терміналі без зайвих дозволів.

```sh
cd "$HOME/sonic-archive-app"
cp -n instance.json instance.json.pre-ha
nano instance.json  # "api_v1": true
python3 -m json.tool instance.json >/dev/null && systemctl --user restart sonic-archive.service
python3 server/api_v1.py data issue HomeAssistant 90 library stream covers playlists audiobooks favorites history
```

## 4. Home Assistant Container

Розпакуйте ZIP до каталогу конфігурації HA й перезапустіть HA. Налаштування → Пристрої та служби → Додати інтеграцію → Sonic Archive. Укажіть ім’я, базову URL-адресу й токен. HTTP лише для loopback або IPv4 Tailscale, інакше потрібен довірений HTTPS. На одному сервері в режимі host використайте loopback, якщо Sonic його слухає.

```sh
# /config → custom_components/sonic_archive/manifest.json
unzip sonic-archive-ha-0.2.2.zip -d /path/to/ha-config
docker restart homeassistant
```

`http://127.0.0.1:8787` · `http://100.x.y.z:8787` · `https://music.example.org`

Виберіть дозволені програвачі й основний вихід. Колонці має бути доступна внутрішня адреса HA. Виберіть повне, просте або власне меню та позначте розділи. Авто використовує мову HA, вручну доступні EN/PL/UK/RU. Для решти мов — англійська. Кнопки + і ♥ зберігають особисті списки HA. Списки Sonic лише для читання, спочатку вони порожні. Не відкривайте спільний доступ до приватних списків.

![Sonic Archive](screenshots/menu.png)

![Home Assistant](screenshots/ha.png)

## 5. HTTP 401 / 403

401: замініть токен і авторизуйтеся повторно. 403: перевірте дозволи. Строк дії 1–90 днів. Після перевірки відкличте старий токен за ID. Перед оновленням збережіть /config і замініть лише каталог компонента. Для відкату поверніть попередній каталог, перезапустіть HA та відкличте непотрібні токени.

```sh
python3 server/api_v1.py data list
# python3 server/api_v1.py data revoke TOKEN_ID
```
