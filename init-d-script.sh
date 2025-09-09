#!/bin/sh
### BEGIN INIT INFO
# Provides:          zap-proxy
# Required-Start:    $network
# Required-Stop:     $network
# Default-Start:     2 3 4 5
# Default-Stop:      0 1 6
# Short-Description: Enigma2 zap+stream proxy
### END INIT INFO

DAEMON=/usr/bin/python2
DAEMON_OPTS="/usr/local/bin/zap-proxy.py"
NAME=zap-proxy
PIDFILE=/var/run/$NAME.pid
LOGFILE=/var/log/$NAME.log

case "$1" in
  start)
    if [ -f "$PIDFILE" ] && kill -0 $(cat "$PIDFILE") 2>/dev/null; then
      echo "$NAME already running"
      exit 0
    fi
    echo "Starting $NAME..."
    nohup $DAEMON $DAEMON_OPTS >>"$LOGFILE" 2>&1 &
    echo $! > "$PIDFILE"
    ;;
  stop)
    if [ -f "$PIDFILE" ]; then
      PID=$(cat "$PIDFILE")
      echo "Stopping $NAME..."
      kill "$PID" 2>/dev/null || true
      rm -f "$PIDFILE"
    else
      echo "$NAME not running"
    fi
    ;;
  restart)
    $0 stop
    sleep 1
    $0 start
    ;;
  status)
    if [ -f "$PIDFILE" ] && kill -0 $(cat "$PIDFILE") 2>/dev/null; then
      echo "$NAME is running (pid $(cat $PIDFILE))"
    else
      echo "$NAME is not running"
      exit 1
    fi
    ;;
  *)
    echo "Usage: $0 {start|stop|restart|status}"
    exit 1
    ;;
esac

exit 0
