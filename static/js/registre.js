document.addEventListener("DOMContentLoaded", function () {

    const searchInput = document.getElementById("searchInput");
    const typeFilter = document.getElementById("typeFilter");
    const statutFilter = document.getElementById("statutFilter");
    const rows = document.querySelectorAll("#registreTable tbody tr");

    function filterTable() {

        const search = searchInput.value.toLowerCase();
        const type = typeFilter.value;
        const statut = statutFilter.value;

        rows.forEach(row => {

            const code = row.cells[0].innerText.toLowerCase();
            const nom = row.cells[1].innerText.toLowerCase();
            const rowType = row.cells[2].innerText;
            const rowStatut = row.cells[3].innerText;

            const matchSearch = code.includes(search) || nom.includes(search);
            const matchType = !type || rowType === type;
            const matchStatut = !statut || rowStatut === statut;

            row.style.display = (matchSearch && matchType && matchStatut)
                ? ""
                : "none";
        });
    }

    searchInput.addEventListener("keyup", filterTable);
    typeFilter.addEventListener("change", filterTable);
    statutFilter.addEventListener("change", filterTable);

});
