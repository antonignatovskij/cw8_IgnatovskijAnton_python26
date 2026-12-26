const privateAccessForm = document.getElementById("private-access-form");
const privateUsers = document.getElementById("private-users");
const privateAccessError = document.getElementById("private-access-error");

function sendPrivateAccessRequest(method, url, button, data, onSuccess) {
    const csrfToken = privateAccessForm.elements.csrfmiddlewaretoken.value;
    const xhr = new XMLHttpRequest();
    xhr.open(method, url);
    xhr.setRequestHeader("X-CSRFToken", csrfToken);
    xhr.responseType = "json";

    privateAccessError.textContent = "";
    button.disabled = true;

    xhr.onload = function () {
        if (xhr.status === 201 || xhr.status === 204) {
            onSuccess(xhr.response);
        } else {
            privateAccessError.textContent = xhr.response?.detail || "Не удалось обновить доступ.";
        }
    };

    xhr.onerror = function () {
        privateAccessError.textContent = "Ошибка сети.";
    };

    xhr.onloadend = function () {
        button.disabled = false;
    };

    xhr.send(data);
}

function addPrivateUser(user) {
    const row = document.createElement("li");
    row.className = "list-group-item d-flex justify-content-between align-items-center gap-2";

    const link = document.createElement("a");
    link.className = "text-break";
    link.href = user.profile_url;
    link.textContent = user.username;

    const button = document.createElement("button");
    button.type = "button";
    button.className = "btn btn-sm btn-outline-danger";
    button.textContent = "Удалить";
    button.dataset.removeUrl = user.remove_url;
    button.setAttribute("aria-label", `Удалить доступ для ${user.username}`);

    document.getElementById("private-users-empty")?.remove();
    row.append(link, button);
    privateUsers.append(row);
}

function onPrivateAccessAdd(event) {
    event.preventDefault();
    const button = privateAccessForm.querySelector('[type="submit"]');

    sendPrivateAccessRequest("POST", privateAccessForm.action, button, new FormData(privateAccessForm), function (user) {
        addPrivateUser(user);
        privateAccessForm.reset();
    });
}

function onPrivateAccessDelete(event) {
    const button = event.target.closest("[data-remove-url]");
    if (!button) {
        return;
    }

    sendPrivateAccessRequest("DELETE", button.dataset.removeUrl, button, null, function () {
        button.closest("li").remove();

        if (privateUsers.children.length === 0) {
            const empty = document.createElement("li");
            empty.id = "private-users-empty";
            empty.className = "list-group-item text-body-secondary";
            empty.textContent = "Доступ пока никому не выдан.";
            privateUsers.append(empty);
        }
    });
}

privateAccessForm.addEventListener("submit", onPrivateAccessAdd);
privateUsers.addEventListener("click", onPrivateAccessDelete);
