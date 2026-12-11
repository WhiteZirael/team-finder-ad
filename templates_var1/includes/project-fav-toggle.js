<script>
  document.addEventListener("DOMContentLoaded", () => {
    const isFavoritesPage = document.body.dataset.page === "favorites";
    document.querySelectorAll(".project-fav-icon").forEach(button => {
      button.addEventListener("click", () => {
        window.postProjectAction(button, ({ favorited }) => {
          if (isFavoritesPage && !favorited) {
            button.closest(".project-card").remove();
            if (!document.querySelector(".project-card")) {
              document.getElementById("empty-favorite-template").hidden = false;
            }
            return;
          }

          button.classList.toggle("favorite", favorited);
          button.classList.toggle("not-favorite", !favorited);
          button.dataset.fav = String(favorited);
          button.setAttribute("aria-pressed", String(favorited));
          button.title = favorited ? "Убрать из избранного" : "Добавить в избранное";
        });
      });
    });
  });
</script>
