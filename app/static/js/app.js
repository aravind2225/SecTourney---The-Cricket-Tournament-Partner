function formatJSON() {

    const textarea = document.getElementById("parsed_json");

    if (!textarea) return;

    try {

        const parsed = JSON.parse(textarea.value);

        textarea.value = JSON.stringify(
            parsed,
            null,
            4
        );

    } catch (error) {

        alert("Invalid JSON: " + error.message);

    }

}