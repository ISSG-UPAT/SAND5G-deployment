#!/bin/bash

mkdir -p logs

nikto \
-h http://localhost \
-ask no \
-nointeractive \
-Display V \
-Plugins "@@ALL" \
-Cgidirs all \
-Format xml\
-output logs/nikto.xml
