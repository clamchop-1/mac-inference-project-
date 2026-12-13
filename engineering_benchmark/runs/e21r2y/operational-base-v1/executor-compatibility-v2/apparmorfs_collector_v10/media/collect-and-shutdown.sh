#!/usr/bin/env bash
# Run only after the read-only EXECBASE ISO is mounted at /mnt/execcompat.
set +e
MOUNT=/mnt/execcompat
collect_status=125
mount_status=125
if [ "$(/usr/bin/id -u)" -eq 0 ]; then
    read -r fs opts < <(/usr/bin/findmnt -n -o FSTYPE,OPTIONS --target "$MOUNT" 2>/dev/null)
    if [ "$fs" = iso9660 ] && [[ ",$opts," == *,ro,* ]]; then
        mount_status=0
        /usr/bin/python3 -I "$MOUNT/collect.py"
        collect_status=$?
    fi
else
    collect_status=126
    mount_status=126
fi
printf 'COMPAT_COLLECTION_EXIT=%s MOUNT_EXIT=%s\n' "$collect_status" "$mount_status"
printf 'NODEQUAL_SHUTDOWN_INITIATED_UTC='
date -u +'%Y-%m-%dT%H:%M:%SZ'
sync
/usr/bin/systemctl poweroff
poweroff_status=$?
if [ "$poweroff_status" -ne 0 ]; then
    /sbin/poweroff
fi
exit "$collect_status"
