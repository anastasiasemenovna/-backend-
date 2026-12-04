# Помощь рядом

Backend

## Пример комманд
curl -s -X POST http://127.0.0.1:8000/users -H "Content-Type: application/json" -d '{"name":"Анна","role":"customer","lat":55.75,"lon":37.61}'
curl -s -X POST http://127.0.0.1:8000/users -H "Content-Type: application/json" -d '{"name":"Иван","role":"helper","lat":55.751,"lon":37.612,"skills":["переноска"],"has_transport":false}'
curl -s -X POST http://127.0.0.1:8000/tasks -H "Content-Type: application/json" -d '{"customer_id":"<uid>","description":"перенести коробки","category":"physical","lat":55.75,"lon":37.61}'
curl -s -X POST http://127.0.0.1:8000/tasks/<tid>/publish
curl -s http://127.0.0.1:8000/tasks/<tid>/candidates
curl -s -X POST http://127.0.0.1:8000/tasks/<tid>/responses -H "Content-Type: application/json" -d '{"helper_id":"<helper_uid>"}'
curl -s -X POST http://127.0.0.1:8000/tasks/<tid>/responses/<rid>/accept
curl -s -X POST http://127.0.0.1:8000/tasks/<tid>/confirm-done
curl -s http://127.0.0.1:8000/tasks

## Автор

Имя: Анастасия Юферева
Группа: ЭФБО-13-25
