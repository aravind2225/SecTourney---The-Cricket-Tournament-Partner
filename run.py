from app import create_app

app = create_app()

if __name__ == "__main__":

    print("=" * 45)
    print("          SECTOURNEY")
    print("      Cricket Tournament Partner")
    print("=" * 45)

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )