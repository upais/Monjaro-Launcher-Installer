# Описание

В прошивке 2.5+ разработчики сделали ужасный формат иконок. Точнее, он нормальный, но для приложений, которые спецально под них создавались.
Мне они совсем не нравятся и решил вернуть иконки от версии 2.0, а за одно поменять местами разделы "Пользовательские" и Системные", т.к. последние довольно редко используются.
Установить измененный Launcher как простое приложение нельзя из-за отличий подписей. По этому было сделано это приложение, которое:
1) Устанавливает актуальную версию с формой иконок от 2.0
2) Устанавливает оригинальную от 2.5 с формой иконок от 2.0
3) Устанавливает оригинальную от 2.5 (с нее можно штатным образом обновится из приложения ENCars)
4) Делает резервную копию вашего launcher и восстанавливает его.

Так как все действия происходят через ADB, то требуется его открыть. В приложении есть соответствующая функция, но иногда ГУ глючит и требуется зайти в "Инженерное меню" на страницу активации ADB.

Я проверял работу только на своем авто - дорест, 2023-2024г с прошивкой 2.0+ от ENCars. В теории, должно работать с любой 2.0+, но проверить не могу.


# Если хочется в ручную, то через ADB:

=======================
Обновление:
=======================

1) adb root
2) adb remount

3) # Заменяем APK
adb push "Downloads/Monjaro_launcher_2.5/Launcher3_v2_5_MOD_v2.apk" \
  /system/priv-app/oneOS_Launcher3/oneOS_Launcher3.apk

4) # Восстанавливаем права и SELinux-контекст
adb shell chmod 644 /system/priv-app/oneOS_Launcher3/oneOS_Launcher3.apk
adb shell chown 0:0 /system/priv-app/oneOS_Launcher3/oneOS_Launcher3.apk
adb shell restorecon /system/priv-app/oneOS_Launcher3/oneOS_Launcher3.apk

5) # Проверка, используется ли лаунчер из /data/app
adb shell pm path com.android.launcher3
Если вывод типа:
package:/data/app/com.android.launcher3-.../base.apk

То выполняем:
adb shell pm uninstall -k com.android.launcher3

Если вывод:
package:/system/priv-app/oneOS_Launcher3/oneOS_Launcher3.apk
То выполнять "adb shell pm uninstall -k com.android.launcher3" НЕ нужно.

6) # Сбрасываем записи на накопитель
adb shell sync

7) # Перезагружаем устройство
adb reboot

=======================
Откат на оригинал:
=======================

1) adb root
2) adb remount

3) # Заменяем APK
adb push "Downloads/Monjaro_launcher_2.5/Backups/Launcher3_original_2_5.apk" \
  /system/priv-app/oneOS_Launcher3/oneOS_Launcher3.apk

4) # Восстанавливаем права и SELinux-контекст
adb shell chmod 644 /system/priv-app/oneOS_Launcher3/oneOS_Launcher3.apk
adb shell chown 0:0 /system/priv-app/oneOS_Launcher3/oneOS_Launcher3.apk
adb shell restorecon /system/priv-app/oneOS_Launcher3/oneOS_Launcher3.apk

5) # Проверка, используется ли лаунчер из /data/app
adb shell pm path com.android.launcher3
Если вывод типа:
package:/data/app/com.android.launcher3-.../base.apk

То выполняем:
adb shell pm uninstall -k com.android.launcher3

Если вывод:
package:/system/priv-app/oneOS_Launcher3/oneOS_Launcher3.apk
То выполнять "adb shell pm uninstall -k com.android.launcher3" НЕ нужно.

6) # Сбрасываем записи на накопитель
adb shell sync

7) # Перезагружаем устройство
adb reboot

=======================
Выгрузить текущий:
=======================

adb pull /system/priv-app/oneOS_Launcher3/oneOS_Launcher3.apk ~/Downloads/