#!/bin/bash
# Magic Learning - Service Management Script

PROJECT_DIR="/Users/yuzhe/Desktop/university-study-agent"

case "$1" in
  start)
    echo "Starting services..."
    cd "$PROJECT_DIR/backend"
    nohup venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 > backend.log 2>&1 &
    echo "Backend started with PID: $!"

    cd "$PROJECT_DIR/frontend"
    nohup npm run dev > frontend.log 2>&1 &
    echo "Frontend started with PID: $!"

    echo ""
    echo "✅ Services started!"
    sleep 3
    $0 status
    ;;

  stop)
    echo "Stopping services..."
    lsof -ti:3000 | xargs kill 2>/dev/null && echo "Frontend stopped" || echo "Frontend not running"
    lsof -ti:8000 | xargs kill 2>/dev/null && echo "Backend stopped" || echo "Backend not running"
    ;;

  restart)
    echo "Restarting services..."
    $0 stop
    sleep 2
    $0 start
    ;;

  status)
    echo "Service Status:"
    echo "==============="

    # Check backend
    if lsof -i:8000 > /dev/null 2>&1; then
      BACKEND_PID=$(lsof -ti:8000)
      echo "✅ Backend:  RUNNING (PID: $BACKEND_PID) - http://localhost:8000"
      curl -s http://localhost:8000/ | head -c 100
      echo ""
    else
      echo "❌ Backend:  NOT RUNNING"
    fi

    # Check frontend
    if lsof -i:3000 > /dev/null 2>&1; then
      FRONTEND_PID=$(lsof -ti:3000)
      echo "✅ Frontend: RUNNING (PID: $FRONTEND_PID) - http://localhost:3000"
    else
      echo "❌ Frontend: NOT RUNNING"
    fi
    ;;

  logs)
    case "$2" in
      backend)
        tail -f "$PROJECT_DIR/backend/backend.log"
        ;;
      frontend)
        tail -f "$PROJECT_DIR/frontend/frontend.log"
        ;;
      *)
        echo "Usage: $0 logs [backend|frontend]"
        ;;
    esac
    ;;

  *)
    echo "Magic Learning - Service Management"
    echo "===================================="
    echo ""
    echo "Usage: $0 {start|stop|restart|status|logs}"
    echo ""
    echo "Commands:"
    echo "  start    - Start both frontend and backend"
    echo "  stop     - Stop both services"
    echo "  restart  - Restart both services"
    echo "  status   - Show current status"
    echo "  logs     - View logs (backend|frontend)"
    echo ""
    echo "Examples:"
    echo "  $0 start"
    echo "  $0 status"
    echo "  $0 logs backend"
    echo "  $0 logs frontend"
    exit 1
    ;;
esac
