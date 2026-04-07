document.addEventListener("DOMContentLoaded", function () {

    function lockFields() {

        const typeField = document.getElementById("id_type_structure");
        if (!typeField) return;

        const isIntegree = typeField.value === "INTEGREE";
        const isHors = typeField.value === "HORS";

        const programmeField = document.getElementById("id_programme");

        if (programmeField) {

        if (isHors) {

            programmeField.value = "";

            programmeField.setAttribute("disabled", "disabled");
            programmeField.style.pointerEvents = "none";
            programmeField.style.backgroundColor = "#2a2a2a";

        } else {

            programmeField.removeAttribute("disabled");
            programmeField.style.pointerEvents = "";
            programmeField.style.backgroundColor = "";

        }
    }
        // ===============================
        // CHAMPS PRINCIPAUX
        // ===============================

        const mainFields = [
            "standard_carbone",
            "methodologie_1",
            "methodologie_2",
            "methodologie_3",
            "date_debut_credit",
            "date_fin_credit",
            "entite_detentrice_titre",
            "volume_objectif_total"
        ];

        mainFields.forEach(function (name) {
            const field = document.getElementById("id_" + name);
            if (field) {
                field.readOnly = isIntegree;
                field.style.backgroundColor = isIntegree ? "#2a2a2a" : "";
            }
        });

        // ===============================
        // INLINES (SANS casser Django)
        // ===============================

        document.querySelectorAll(".inline-group").forEach(function (group) {

            const groupId = group.id || "";

            const isPeriode = groupId.includes("periode");
            const isContrat = groupId.includes("contrat");

            if (isPeriode || isContrat) {

                // Ne pas toucher aux hidden inputs !
                group.querySelectorAll("input:not([type=hidden]), select, textarea")
                    .forEach(function (el) {
                        el.readOnly = isIntegree;
                        el.style.pointerEvents = isIntegree ? "none" : "";
                        el.style.backgroundColor = isIntegree ? "#2a2a2a" : "";
                    });

                // Cacher bouton ajouter
                const addBtn = group.querySelector(".add-row");
                if (addBtn) {
                    addBtn.style.display = isIntegree ? "none" : "";
                }

                // Cacher supprimer
                group.querySelectorAll(".delete").forEach(function (link) {
                    link.style.display = isIntegree ? "none" : "";
                });
            }

        });

    }

    lockFields();

    const typeField = document.getElementById("id_type_structure");
    if (typeField) {
        typeField.addEventListener("change", lockFields);
    }

});