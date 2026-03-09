from _wsgi import app
app.run(host='0.0.0.0', port=9092, debug=False, use_reloader=False)
