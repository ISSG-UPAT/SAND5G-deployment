#!/bin/bash

nmap -vv -sC -sV -p- -T5 -oN logs/nmap.log localhost -Pn
