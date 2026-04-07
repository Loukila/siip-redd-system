document.addEventListener("DOMContentLoaded", function () {

    const messages = document.querySelectorAll(".messagelist .warning");

    if (messages.length > 0) {

        const messageText = messages[0].innerText;

        if (messageText.includes("dépasse du programme")) {

            const confirmSave = confirm(
                messageText + "\n\nVoulez-vous enregistrer quand même ?"
            );

            if (confirmSave) {

                const form = document.querySelector("form");

                if (form) {

                    const hiddenInput = document.createElement("input");
                    hiddenInput.type = "hidden";
                    hiddenInput.name = "confirm_overlap";
                    hiddenInput.value = "1";

                    form.appendChild(hiddenInput);

                    form.submit();
                }
            }
        }
    }
});