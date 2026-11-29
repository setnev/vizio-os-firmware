#!/bin/bash

# Update LD_LIBRARY_PATH with the existing paths
export LD_LIBRARY_PATH=.:/vendor/cast_root/basic:/vendor/cast_root/basic/lib:/usr/lib:/vendor/cast_root/vendor/lib/utopia:/vendor/basic

# Add PIPEWIRE_RUNTIME_DIR and DBUS_SESSION_BUS_ADDRESS
export PIPEWIRE_RUNTIME_DIR=/run
export DBUS_SESSION_BUS_ADDRESS=unix:path=/var/run/dbus/system_bus_socket

# Execute the inscape_acr command
./inscape_acr -l 0
