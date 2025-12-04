from app import create_app, db, init_app_data

app = create_app()

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
        init_app_data()
    app.run(debug=True, host="127.0.0.1", port=5000)