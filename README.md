
Man-in-the-middle HTTP server that acts as a zap-first proxy to use SAT boxes with only 1 tuner, such as the VU+ Zero 4K. Without the proxy, the channel must be changed manually in the web interface when, for example, zapping through a playlist in VLC.

# Usage

After installing, simply go to <http://10.8.1.10:8042> (using your own IP address). A `.m3u` playlist should be downloaded, containing something like the following:

```
#EXTM3U 
#EXTVLCOPT--http-reconnect=true
#EXTINF:-1,Das Erste HD
http://10.8.1.10:8042/?ref=1:0:19:283D:3FB:1:C00000:0:0:0:
# ...
```

The script basically does this: Whenever a request is made to

```
http://10.8.1.10:8042/?ref=<SOME ID>
```

It internally performs an HTTP request to

```
http://10.8.1.10/web/zap?sRef=<SOME ID>
```

to switch the tuner to the new channel ("zapping"). It then sends the actual streaming URL to you via an HTTP 302 to:

```
http://10.8.1.10:8001/<SOME ID>
```

This is the actual streaming URL that can be played by e.g. VLC.

The ports are currently hard-coded, as they appear to be the default setting for most Enigma2 boxes. The IP address (in the examples above, `10.8.1.10` is extracted from the URL you want to open).

Tested it with VLC on macOS and VLC on iOS, both are playing the newly generated playlist fine.


# Install

Copy these two files. Depending on your distribution, you can use `scp` or copy and paste the content manually. You may need to connect using an old algorithm: `ssh -oHostKeyAlgorithms=+ssh-rsa root@10.8.1.10`.

- `/usr/local/bin/zap-proxy.py`
- `/etc/init.d/zap-proxy`

Run these commands:

    chmod +x /usr/local/bin/zap-proxy.py

    chmod +x /etc/init.d/zap-proxy
    update-rc.d zap-proxy defaults
    /etc/init.d/zap-proxy start

Inspect if it's running correctly with:

    /etc/init.d/zap-proxy status
    tail -f /var/log/zap-proxy.log
