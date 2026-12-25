## Описание

В прошивке 2.5+ разработчики сделали ужасный формат иконок. Точнее, он нормальный, но для приложений, которые спецально под них создавались.
Мне они совсем не нравятся и решил вернуть иконки от версии 2.0, а за одно поменять местами разделы "Пользовательские" и Системные", т.к. последние довольно редко используются.
Установить измененный Launcher как простое приложение нельзя из-за отличий подписей. По этому было сделано это приложение, которое:
1) Устанавливает актуальную версию с формой иконок от 2.0
2) Устанавливает оригинальную от 2.5 с формой иконок от 2.0
3) Устанавливает оригинальную от 2.5 (с нее можно штатным образом обновится из приложения ENCars)
4) Делает резервную копию вашего launcher и восстанавливает его.

Так как все действия происходят через ADB, то требуется его открыть. В приложении есть соответствующая функция, но иногда ГУ глючит и требуется зайти в "Инженерное меню" на страницу активации ADB.

Я проверял работу только на своем авто - дорест, 2023-2024г с прошивкой 2.0+ от ENCars. В теории, должно работать с любой 2.0+, но проверить не могу.

В релизах лежат APK все версии Launcher для ручной установки, если хотите установить через приложение, то качать нужно только "Monjaro-Launcher-Installer-x.x.apk"
Размер приложения такой большой, потому что в него вшиты все три APK по 60мб каждый.

## Скриншоты:
До:
<img width="1920" height="720" alt="Screenshot_20261224-173235" src="https://github.com/user-attachments/assets/f21e8b94-ab0d-49d7-9fe5-6ecbcb0df7ce" />

После:
<img width="1920" height="720" alt="Screenshot_20261224-170135" src="https://github.com/user-attachments/assets/e1845ed3-2303-45a1-b6f9-2c1b589f0b9c" />

Приложение:
<img width="1920" height="720" alt="Screenshot_20261224-173324" src="https://github.com/user-attachments/assets/427807bd-6936-4a9b-85f1-5118b6bb9381" />


## Установка Launcher MOD v2 через ADB

### 1. Получаем root и перемонтируем раздел

```bash
adb root
adb remount
```

### 2. Заменяем APK

```bash
adb push "Downloads/Monjaro_launcher_2.5/Launcher3_v2_5_MOD_v2.apk" \
  /system/priv-app/oneOS_Launcher3/oneOS_Launcher3.apk
```

### 3. Восстанавливаем права и SELinux-контекст

```bash
adb shell chmod 644 /system/priv-app/oneOS_Launcher3/oneOS_Launcher3.apk
adb shell chown 0:0 /system/priv-app/oneOS_Launcher3/oneOS_Launcher3.apk
adb shell restorecon /system/priv-app/oneOS_Launcher3/oneOS_Launcher3.apk
```

### 4. Проверяем расположение Launcher

```bash
adb shell pm path com.android.launcher3
```

Если вывод содержит `/data/app/`, например

```text
package:/data/app/com.android.launcher3-.../base.apk
```

Выполняем

```bash
adb shell pm uninstall -k com.android.launcher3
```

Если вывод содержит системный путь

```text
package:/system/priv-app/oneOS_Launcher3/oneOS_Launcher3.apk
```

Команду удаления выполнять **не нужно**.

### 5. Сбрасываем записи на накопитель

```bash
adb shell sync
```

### 6. Перезагружаем Android

```bash
adb reboot
```

---

# Откат на Original 2.5

### 1. Получаем root и перемонтируем раздел

```bash
adb root
adb remount
```

### 2. Возвращаем оригинальный APK

```bash
adb push "Downloads/Monjaro_launcher_2.5/Backups/Launcher3_original_2_5.apk" \
  /system/priv-app/oneOS_Launcher3/oneOS_Launcher3.apk
```

### 3. Восстанавливаем права и SELinux-контекст

```bash
adb shell chmod 644 /system/priv-app/oneOS_Launcher3/oneOS_Launcher3.apk
adb shell chown 0:0 /system/priv-app/oneOS_Launcher3/oneOS_Launcher3.apk
adb shell restorecon /system/priv-app/oneOS_Launcher3/oneOS_Launcher3.apk
```

### 4. Проверяем расположение Launcher

```bash
adb shell pm path com.android.launcher3
```

Если активный APK находится в `/data/app/`, выполняем

```bash
adb shell pm uninstall -k com.android.launcher3
```

Если указан системный путь `/system/priv-app/`, удаление выполнять **не нужно**.

### 5. Сбрасываем записи и перезагружаем Android

```bash
adb shell sync
adb reboot
```

---

# Выгрузка текущего Launcher

### Системный APK

```bash
adb pull /system/priv-app/oneOS_Launcher3/oneOS_Launcher3.apk ~/Downloads/
```

### Активный APK из /data/app

Сначала получаем путь

```bash
adb shell pm path com.android.launcher3
```
Затем используем полученный путь без префикса package:.
