#!/system/bin/sh
# One operation per invocation. Keep all writable-system steps in this process.
umask 077
export LC_ALL=C
op=$1
container=$2
pkg=com.android.launcher3
dir=/system/priv-app/oneOS_Launcher3
system=$dir/oneOS_Launcher3.apk
store=/data/local/monjaro-launcher-installer
external=/sdcard/Download/backup_launcher
backup=$external/Launcher3_backup.apk
fail(){ echo "ERROR $*" >&2; exit 1; }
mode(){ grep ' / ext4 ' /proc/mounts | cut -d' ' -f4 | cut -d, -f1; }
hashfile(){
    result=$(sha256sum "$1") || return 1
    result=${result%% *}
    [ "${#result}" = 64 ] || return 1
    printf '%s\n' "$result"
}
matchfile(){ [ -f "$1" ] && [ ! -L "$1" ] && [ "$(hashfile "$1")" = "$2" ]; }
copycheck(){
    cp "$1" "$2" && matchfile "$2" "$3" || fail "Не удалось проверить копию $2"
}
active_path(){
    value=$(pm path "$pkg") || return 1
    value=${value#package:}
    case "$value" in
      "$system") ;;
      /data/app/com.android.launcher3-*/base.apk)
        printf '%s\n' "$value" | grep -Eq '^/data/app/com\.android\.launcher3-[a-zA-Z0-9_+=-]+/base\.apk$' || return 1
        [ "$(printf '%s' "$value" | wc -l)" -eq 0 ] || return 1 ;;
      *) return 1 ;;
    esac
    [ -f "$value" ] && [ ! -L "$value" ] || return 1
    printf '%s\n' "$value"
}
[ "$(id -u)" = 0 ] || fail 'Нет root'
[ "$(getprop ro.product.device)" = kx11_high ] && [ "$(getprop ro.build.version.sdk)" = 28 ] || fail 'Поддерживается только kx11_high, Android 9'
[ "$(getprop ro.build.system_root_image)" = true ] || fail 'Неизвестная схема разделов'
[ -f "$system" ] && [ ! -L "$system" ] && [ ! -L "$dir" ] || fail 'Не найден штатный системный путь Launcher'
[ ! -L "$store" ] || fail 'Неверный служебный каталог'
mkdir -p "$store" && chmod 700 "$store" || fail 'Не создан служебный каталог'
[ "$(stat -c %u "$store")" = 0 ] || fail 'Проверьте владельца каталога'
boot=$(cat /proc/sys/kernel/random/boot_id) || fail 'Не удалось прочитать boot_id'
[ -n "$boot" ] || fail 'Пустой boot_id'
lock=$store/lock
if ! mkdir "$lock" 2>/dev/null; then
    read oldboot pid < "$lock/owner" || fail 'Проверьте блокировку операции'
    if [ "$oldboot" = "$boot" ] && kill -0 "$pid" 2>/dev/null; then fail 'Операция уже выполняется'; fi
    rm -f "$lock/owner" && rmdir "$lock" && mkdir "$lock" || fail 'Блокировка'
fi
echo "$boot $$" > "$lock/owner" || exit 1
rw=0
temp=$dir/.mli-stage-$$
old=$dir/.mli-previous
work=$store/work-$$
swap=0
reboot_needed=0
restored=
checked_sync(){
    syncstage=$1
    echo "SYNC $1 BEGIN"
    sync
    sync_status=$?
    echo "SYNC $1 rc=$sync_status"
    if [ "$sync_status" != 0 ]; then
        echo "ERROR Сбой sync ($1, код $sync_status). Не перезагружайте ГУ до проверки." >&2
        return 1
    fi
    return 0
}
seal_system(){
    sealrc=0
        rm -f "$temp" || sealrc=1
        checked_sync pre_ro || sealrc=1
        tries=0
        while [ "$(mode)" != ro ] && [ "$tries" -lt 3 ]; do
            tries=$((tries+1))
            echo "RO_ATTEMPT $tries"
            mount -o remount,ro / && break
            sleep 1
        done
        if [ "$(mode)" = ro ]; then
            echo 'RO Подтверждён режим только для чтения'
        else
            echo 'ERROR Не удалось вернуть / в ro. Проверьте ГУ перед дальнейшими действиями.'
            sealrc=1
        fi
    rw=0
    return "$sealrc"
}
finish(){
    rc=$?
    trap - EXIT HUP INT TERM
    if [ "$rw" = 1 ]; then
        if [ "$swap" = 1 ]; then
            if mv -f "$old" "$system" && matchfile "$system" "$sysHash"; then
                echo 'ROLLBACK Системный APK возвращён'
            else
                echo 'ERROR Не подтверждён откат системного APK. Проверьте файлы до перезагрузки.'
                rc=1
            fi
        elif [ -f "$old" ]; then
            echo "LINK Ссылка для отката оставлена до следующей замены"
        fi
        seal_system || rc=1
    fi
    if [ -d "$work" ]; then
        rm -f "$work/selected" "$work/update" "$work/active" "$work/system" "$work/meta"
        rmdir "$work" 2>/dev/null || :
    fi
    rm -f "$store/pending-$$" "$store/input-$$"
    if [ "$op" != check ] || [ "$reboot_needed" = 1 ]; then
        checked_sync final || rc=1
        if [ "$reboot_needed" = 1 ]; then
            if ! matchfile "$system" "$expected_after"; then
                echo 'ERROR SHA-256 после sync не совпал. Не перезагружайте ГУ.'
                rc=1
            else
                echo "HASH_OK $expected_after"
            fi
            if [ "$(mode)" != ro ]; then
                echo 'ERROR Режим ro не подтверждён. Не повторяйте установку. Проверьте состояние раздела.'
                rc=1
            fi
        fi
    fi
    if [ "$rc" = 0 ] && [ -n "$restored" ]; then
        if [ "$(active_path)" != "$restored" ] || ! matchfile "$restored" "$sourceHash" || ! matchfile "$system" "$baseHash" || [ "$(mode)" != ro ]; then
            echo 'ERROR Итоговая проверка восстановления не пройдена'
            rc=1
        fi
    fi
    rm -f "$lock/owner"
    rmdir "$lock"
    if [ "$rc" = 0 ]; then
        if [ "$reboot_needed" = 1 ]; then
            echo 'REBOOT Подождите 1 минуту, затем перезагрузите Android и проверьте Launcher.'
            if [ "$next" = update ]; then echo 'CONTINUE Обновление ещё не восстановлено. После перезагрузки откройте установщик и подключитесь к ADB.'; fi
        fi
        echo 'DONE'
    fi
    exit "$rc"
}
trap finish EXIT
trap 'exit 130' HUP INT TERM
mkdir "$work" || fail 'Не удалось подготовить каталог операции'
current=$(active_path) || fail 'Launcher не зарегистрирован, содержит split APK или путь изменился. Проверьте ГУ.'
kind=SYSTEM
[ "$current" = "$system" ] || kind=DATA
sysHash=$(hashfile "$system") || fail 'Не читается системный APK'
activeHash=$sysHash
if [ "$kind" = DATA ]; then activeHash=$(hashfile "$current") || fail 'Не читается обновление'; fi
echo "PATH $current"
echo "ACTIVE $activeHash"
echo "SYSTEM $sysHash"
echo "MOUNT $(mode)"
echo "BOOT $boot"
ls -lZ "$system"
df -k / /data /sdcard 2>/dev/null || :
resume=0
state=$store/pending
main=$store/main
if [ -f "$state" ]; then
    read lastboot next expected < "$state" || fail 'Повреждена запись о перезагрузке'
    if [ "$lastboot" = "$boot" ]; then
        expected_after=$expected
        reboot_needed=1
        [ "$op" = check ] && exit 0
        fail 'Есть незавершённая операция. Нажмите «Проверить Launcher».'
    fi
    # A verified system base can already have a newer active APK.
    # Do not consume the second stage of a DATA restore.
    if { [ "$next" = update ] || [ "$next" = paired ]; } && [ "$kind" = DATA ] && [ "$sysHash" = "$expected" ]; then
        read priorKind priorActive priorBase < "$main/meta" && [ "$priorKind" = DATA ] && [ "$priorActive" = "$activeHash" ] && [ "$priorBase" = "$sysHash" ] && [ "$(mode)" = ro ] || fail 'Активное обновление отличается от сохранённого. Проверьте журнал.'
        rm -f "$state" || fail 'Не удалён маркер перезагрузки'
        echo "PAIR_OK $activeHash"
    elif [ "$next" = verify ] && [ "$kind" = DATA ] && [ "$sysHash" = "$expected" ] && [ "$(mode)" = ro ]; then
        [ "$(active_path)" = "$current" ] && matchfile "$current" "$activeHash" || fail 'Активный Launcher изменился. Повторите проверку.'
        rm -f "$state" || fail 'Не удалён маркер перезагрузки'
        echo 'BASE_OK Системная версия проверена. Активно обновление из /data/app.'
    elif [ "$sysHash" = "$expected" ] && [ "$kind" = SYSTEM ]; then
        echo 'SYSTEM_OK Android использует записанный системный APK'
        if [ "$next" = update ] || [ "$next" = paired ]; then
            [ "$(mode)" = ro ] || fail 'Не подтверждён режим только для чтения'
            case "$op" in
                cancel_restore)
                    [ "$(active_path)" = "$system" ] && matchfile "$system" "$expected" || fail 'Состояние Launcher изменилось'
                    rm -f "$state" || fail 'Не удалось отменить восстановление'
                    echo 'CANCELLED Системная версия оставлена. Резервная копия не изменена.'
                    exit 0 ;;
                restore) resume=1 ;;
                *) echo 'RESUME Восстановлена только системная версия.'; exit 0 ;;
            esac
        else
            rm -f "$state" || fail 'Не удалён маркер перезагрузки'
        fi
    else
        echo 'WARNING После перезагрузки активен другой APK. Сверьте путь и журнал.'
        case "$op" in check|restore) ;; *) fail 'Сначала проверьте состояние Launcher' ;; esac
    fi
fi
[ "$op" != cancel_restore ] || fail 'Нет незавершённого восстановления'
# Identify the active APK, independently of its location and the system base.
is_builtin(){
    case "$1" in
        @BUILTIN_HASHES@) return 0 ;;
        *) return 1 ;;
    esac
}
builtin=0
if is_builtin "$activeHash"; then
    builtin=1
    echo 'BUILTIN Текущая версия Launcher уже есть в приложении. Резервная копия не создана.'
    [ "$op" != backup ] || exit 0
fi
copyState=missing
metaOK=0
if [ -f "$main/meta" ] && read sourceKind sourceHash baseHash < "$main/meta"; then
    metaOK=1
    if ! is_builtin "$sourceHash" && [ ! -L "$external" ] && [ ! -L "$backup" ] && [ ! -e "$backup" ] && [ "$op" != backup ] && matchfile /sdcard/backup/Launcher3_backup.apk "$sourceHash"; then
        mkdir -p "$external" || fail 'Не создан каталог копии'
        migrated=$(mktemp "$external/.migrate-XXXXXX") || fail 'Ошибка переноса'
        copycheck /sdcard/backup/Launcher3_backup.apk "$migrated" "$sourceHash"
        mv -f "$migrated" "$backup" || fail 'Ошибка переноса копии'
        checked_sync migration || exit 1
    fi
fi
if [ -L "$external" ] || [ -L "$backup" ] || [ -e "$backup" ]; then
    copyState=invalid
    if [ "$metaOK" = 1 ] && [ ! -L "$external" ] && matchfile "$backup" "$sourceHash"; then
        case "$sourceKind" in
          SYSTEM) [ "$sourceHash" = "$baseHash" ] && copyState=valid ;;
          DATA) matchfile "$main/system" "$baseHash" && copyState=valid ;;
        esac
    fi
fi
case "$copyState" in
    valid) echo "COPY $sourceKind $sourceHash" ;;
    missing)
        echo 'COPY_MISSING Резервная копия отсутствует.'
        case "$op" in
            restore) fail 'Резервная копия не найдена. Восстановление невозможно.' ;;
            check) [ "$builtin" = 1 ] || echo 'WARNING Копии нет. При установке она будет создана автоматически.' ;;
        esac ;;
    invalid)
        reason='Не удалось проверить резервную копию. Чтобы заменить её, нажмите «Сделать резервную копию текущего Launcher».'
        if [ "$builtin" = 1 ]; then
            reason='Не удалось проверить сохранённую копию. Сохраните её отдельно и проверьте файл перед установкой.'
        fi
        echo "WARNING $reason" 
        case "$op" in check|backup|clear) ;; *) fail "$reason" ;; esac ;;
esac
[ "$op" = check ] && exit 0
[ "$(mode)" = ro ] || fail 'Ожидался исходный режим ro для /'
# The public file is never trusted without a digest saved outside shared storage.
snapshot(){
    copycheck "$current" "$work/active" "$activeHash"
    if [ "$kind" = DATA ]; then copycheck "$system" "$work/system" "$sysHash"; fi
    echo "$kind $activeHash $sysHash" > "$work/meta" || fail 'Не записан источник копии'
    checked_sync snapshot || exit 1
}
publish(){
    is_builtin "$activeHash" && fail 'Копирование встроенной версии запрещено'
    [ ! -L "$external" ] && mkdir -p "$external" || fail 'Нет доступа к каталогу копий'
    [ ! -L "$backup" ] && [ ! -d "$backup" ] || fail 'Проверьте путь копии'
    if [ "$copyState" = valid ] && [ "$kind" = "$sourceKind" ] && [ "$activeHash" = "$sourceHash" ] && [ "$sysHash" = "$baseHash" ] && matchfile "$backup" "$sourceHash" && { [ "$kind" = SYSTEM ] || matchfile "$main/system" "$baseHash"; }; then
        echo "BACKUP $backup $kind $activeHash"
        return 0
    fi
    publicTemp=$(mktemp "$external/.mli-XXXXXX") || fail 'Нет доступа к каталогу копий'
    copycheck "$work/active" "$publicTemp" "$activeHash"
    if [ "$op" != backup ] && { [ -e "$backup" ] || [ -L "$backup" ]; }; then
        rm -f "$publicTemp"
        fail 'Во время операции появилась другая резервная копия. Проверьте её перед установкой.'
    fi
    prior=$store/replacing
    [ ! -e "$prior" ] || fail 'Проверьте незавершённую запись резервной копии'
    if [ -d "$main" ]; then mv "$main" "$prior" || fail 'Ошибка замены копии'; fi
    if ! mv "$work" "$main" || ! mv -f "$publicTemp" "$backup"; then
        [ ! -d "$main" ] || mv "$main" "$work"
        [ ! -d "$prior" ] || mv "$prior" "$main"
        fail 'Не удалось заменить копию'
    fi
    matchfile "$backup" "$activeHash" || fail 'Не подтверждена внешняя копия'
    checked_sync backup || exit 1
    if [ -d "$prior" ]; then
        rm -f "$prior/meta" "$prior/active" "$prior/system" && rmdir "$prior" || fail 'Ошибка очистки старой копии'
    fi
    echo "BACKUP $backup $kind $activeHash"
}
install_saved_update(){
    [ "$(mode)" = ro ] && matchfile "$system" "$baseHash" || fail 'Системная версия не подтверждена'
    size=$(stat -c %s "$work/update") || fail 'Размер копии'
    matchfile "$work/update" "$sourceHash" || fail 'Изменился APK'
    echo 'UPDATE Установка сохранённого обновления через Android'
    pm install -r -S "$size" < "$work/update"
    pmrc=$?
    echo "INSTALL_RC $pmrc"
    restored=$(active_path) || fail 'Не удалось проверить активный Launcher'
    if [ "$restored" = "$system" ] && [ "$pmrc" != 0 ]; then
        restored=
        return 1
    fi
    [ "$restored" != "$system" ] && matchfile "$restored" "$sourceHash" || fail 'Активное обновление не подтверждено'
    checked_sync update || exit 1
    echo "RESTORED $restored"
    return 0
}
case "$op" in
 clear)
    pm clear --user 0 "$pkg" || fail 'Не удалось очистить данные Launcher'
    echo 'CLEARED Настройки Launcher сброшены'
    exit 0 ;;
 backup) snapshot; publish; exit 0 ;;
 restore)
    [ -f "$main/meta" ] || fail 'Нет описания резервной копии, созданной этим приложением'
    matchfile "$backup" "$sourceHash" || fail 'Внешняя копия отсутствует или SHA-256 не совпадает'
    case "$sourceKind" in
     SYSTEM) [ "$sourceHash" = "$baseHash" ] || fail 'Ошибка метаданных'; copycheck "$backup" "$work/selected" "$baseHash" ;;
     DATA) copycheck "$main/system" "$work/selected" "$baseHash"
           copycheck "$backup" "$work/update" "$sourceHash" ;;
     *) fail 'Неизвестный источник копии' ;;
    esac
    if [ "$resume" = 1 ]; then
        [ "$sourceKind" = DATA ] && [ "$baseHash" = "$sysHash" ] || fail 'Копия не соответствует системной версии'
    fi
    target=$baseHash ;;
 v1|v2|original)
    case "$op" in
#PAYLOADS
    esac
    [ -f "$container" ] || fail 'Не найден APK установщика'
    whole=$((length/4096))
    part=$((length%4096))
    dd if="$container" of="$work/selected" bs=4096 skip="$offset" count="$whole" || fail 'Чтение встроенного APK'
    if [ "$part" -gt 0 ]; then
        dd if="$container" bs=1 skip="$(((offset+whole)*4096))" count="$part" >> "$work/selected" || fail 'Чтение конца APK'
    fi
    matchfile "$work/selected" "$target" || fail 'Встроенный APK не прошёл проверку SHA-256'
    echo "PAYLOAD $op $target" ;;
 *) fail 'Неизвестная операция' ;;
esac
# Pin the active/system pair before any changes. Retain the manual restore point.
if [ "$op" = restore ] && [ "$sourceKind" = DATA ] && [ "$kind" = DATA ] && [ "$sysHash" = "$target" ] && [ "$activeHash" = "$sourceHash" ]; then
    rm -f "$state"; echo 'SAME Копия уже активна в /data/app'; exit 0
fi
snapshot
if [ "$copyState" = missing ] && [ "$builtin" = 0 ]; then
    mv "$work/selected" "$store/input-$$" || fail 'Подготовка копии'
    publish
    mkdir "$work" && mv "$store/input-$$" "$work/selected" || fail 'Подготовка файла'
else
    echo 'CHECKPOINT Временная копия проверена' 
fi
[ "$(active_path)" = "$current" ] && matchfile "$system" "$sysHash" && matchfile "$current" "$activeHash" || fail 'Состояние Launcher изменилось'
if [ "$op" = restore ] && [ "$sourceKind" = DATA ] && [ "$sysHash" = "$target" ]; then
    install_saved_update || fail 'Android не установил обновление. Копия сохранена.'
    rm -f "$state" || fail 'Не удалён маркер перезагрузки'
    exit 0
fi
if [ "$sysHash" = "$target" ] && [ "$kind" = SYSTEM ]; then
    rm -f "$state"
    echo 'SAME Выбранный системный APK уже активен'
    exit 0
fi
if [ "$kind" = DATA ]; then
    dumpsys package "$pkg" | grep -E 'flags=|pkgFlags=' | grep -qw UPDATED_SYSTEM_APP || fail 'Не подтверждён статус обновления системного приложения. Ничего не удалено.'
fi
next=verify
if [ "$op" = restore ] && [ "$sourceKind" = DATA ]; then next=update; fi
echo "$boot $next $target" > "$store/pending-$$" || fail 'Недостаточно места'
if [ "$sysHash" != "$target" ]; then
    echo 'STAGE Проверка свободного места и нового файла'
    [ ! -L "$old" ] && [ ! -e "$temp" ] || fail 'Найдены временные файлы'
    rw=1
    mount -o remount,rw / && [ "$(mode)" = rw ] || fail 'Не удалось открыть / для записи'
    if [ -e "$old" ]; then
        [ -f "$old" ] && [ -f "$store/linkboot" ] && [ "$(cat "$store/linkboot")" != "$boot" ] || fail 'Старая ссылка ещё используется. Проверьте состояние.'
        rm "$old" || fail 'Не удалена предыдущая ссылка'
    fi
    echo "$boot" > "$store/linkboot" || fail 'Ошибка записи boot_id'
    copycheck "$work/selected" "$temp" "$target"
    chown 0:0 "$temp" && chmod 644 "$temp" && restorecon "$temp" || fail 'Ошибка атрибутов'
    [ "$(stat -c %u:%g:%a "$temp")" = 0:0:644 ] && ls -Z "$temp" | grep -q 'u:object_r:system_file:s0' || fail 'Не подтверждены атрибуты нового файла'
    ln "$system" "$old" && matchfile "$old" "$sysHash" || fail 'Не создана ссылка для быстрого отката'
    checked_sync pre_swap || exit 1
    echo 'SWAP Замена APK'
    swap=1
    mv -f "$temp" "$system" && restorecon "$system" && matchfile "$system" "$target" || fail 'Ошибка замены'
    [ "$(stat -c %u:%g:%a "$system")" = 0:0:644 ] && ls -Z "$system" | grep -q 'u:object_r:system_file:s0' || fail 'Проверьте атрибуты APK'
    checked_sync post_swap || exit 1
fi
if [ "$kind" = DATA ]; then
    [ "$(active_path)" = "$current" ] && matchfile "$current" "$activeHash" || fail 'Изменился активный пакет'
    echo 'UNINSTALL Снятие обновления Launcher с сохранением данных'
    pm uninstall -k "$pkg" || fail 'Не удалось снять обновление. Проверьте состояние в журнале.'
fi
swap=0
mv -f "$store/pending-$$" "$state" || fail 'Маркер перезагрузки не сохранён. Проверьте состояние.'
checked_sync commit || exit 1
echo "NEW $target"
expected_after=$target
reboot_needed=1
if [ "$next" = update ]; then
    # Android must see the saved base on a read-only filesystem before installing.
    seal_system || exit 1
    [ "$(active_path)" = "$system" ] || fail 'Системный путь не подтверждён'
    if install_saved_update; then
        next=paired
        echo "$boot $next $target" > "$store/pending-$$" && mv -f "$store/pending-$$" "$state" || fail 'Ошибка записи состояния восстановления'
    else
        echo 'PARTIAL Android отклонил обновление. Восстановлена только системная версия.'
    fi
fi
exit 0
