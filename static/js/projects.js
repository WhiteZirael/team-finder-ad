(function () {
  window.postProjectAction = async function (button, onSuccess) {
    if (button.disabled) return;
    button.disabled = true;
    try {
      const response = await fetch(button.dataset.actionUrl, {
        method: "POST",
        headers: {
          "X-CSRFToken": window.getCookie("csrftoken"),
          "Content-Type": "application/json",
        },
        body: JSON.stringify({}),
      });
      const data = await response.json().catch(() => ({}));
      if (response.status === 401 && data.login_url) {
        const loginUrl = new URL(data.login_url, window.location.origin);
        loginUrl.searchParams.set("next", window.location.pathname + window.location.search);
        window.location.assign(loginUrl);
        return;
      }
      if (!response.ok || data.status !== "ok") {
        throw new Error(data.message || "Не удалось сохранить изменение.");
      }
      onSuccess(data);
    } catch (error) {
      window.toast(error.message, { type: "error" });
    } finally {
      button.disabled = false;
    }
  };

  function appendParticipant(button, participantsList, participantId) {
    const link = document.createElement("a");
    link.href = button.dataset.userUrl;
    link.id = participantId;
    link.innerHTML = [
      '<div class="participant-item">',
      '  <img alt="Аватар" class="participant-avatar">',
      '  <div class="participant-info">',
      '    <span class="participant-name"></span>',
      '    <span class="participant-role">Участник</span>',
      "  </div>",
      "</div>",
    ].join("");
    link.querySelector("img").src = button.dataset.userAvatar;
    link.querySelector(".participant-name").textContent = button.dataset.userName;
    participantsList.appendChild(link);
  }

  document.addEventListener("DOMContentLoaded", () => {
    const completeButton = document.getElementById("complete-project-btn");
    if (completeButton) {
      completeButton.addEventListener("click", () => {
        window.postProjectAction(completeButton, () => {
          document.querySelector(".project-status-black").textContent = "Закрыт";
          completeButton.remove();
          window.toast("Проект завершён");
        });
      });
    }

    const participateButton = document.getElementById("participate-btn");
    const participantsList = document.getElementById("participants-list");
    const participantsCount = document.getElementById("participants-count");
    if (!participateButton || !participantsList || !participantsCount) return;

    const participantId = "participant-" + participateButton.dataset.userId;
    participateButton.addEventListener("click", () => {
      window.postProjectAction(participateButton, ({ participant }) => {
        participateButton.textContent = participant ? "Отказаться от участия" : "Участвовать";
        const card = document.getElementById(participantId);
        if (participant && !card) {
          appendParticipant(participateButton, participantsList, participantId);
        } else if (!participant && card) {
          card.remove();
        }

        const count = participantsList.childElementCount -
          Number(Boolean(document.getElementById("no-participants")));
        participantsCount.textContent = count;
        const empty = document.getElementById("no-participants");
        if (count > 0) {
          empty?.remove();
        } else if (!empty) {
          const message = document.createElement("p");
          message.id = "no-participants";
          message.textContent = "Пока нет участников";
          participantsList.appendChild(message);
        }
      });
    });
  });
})();
