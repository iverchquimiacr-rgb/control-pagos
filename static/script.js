function iniciarDictado() {

    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;

    if (!SpeechRecognition) {
        alert("Tu navegador no soporta reconocimiento de voz");
        return;
    }

    const recognition = new SpeechRecognition();

    recognition.lang = "es-ES";
    recognition.start();

    recognition.onresult = function(event) {

        let texto = event.results[0][0].transcript.toLowerCase();

        console.log("Dictado:", texto);

        let palabras = texto.split(" ");

        let nombre = [];
        let monto = null;
        let observacion = [];

        for (let palabra of palabras) {

            // detectar monto
            if (!monto && !isNaN(palabra)) {
                monto = palabra;
                continue;
            }

            // antes del monto → nombre
            if (!monto) {
                nombre.push(palabra);
            }
            // después del monto → observación
            else {
                observacion.push(palabra);
            }

        }

        document.getElementById("nombre").value = nombre.join(" ");
        document.getElementById("monto").value = monto || "";
        document.getElementById("observacion").value = observacion.join(" ");

    };

}