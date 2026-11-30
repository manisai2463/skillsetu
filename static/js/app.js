document.addEventListener("DOMContentLoaded", () => {
  if (window.lucide) lucide.createIcons();
  document.querySelectorAll("[data-nav-toggle]").forEach((button) => {
    button.addEventListener("click", () => {
      const dashboard = button.closest(".dashboard");
      const isOpen = dashboard.classList.toggle("nav-open");
      button.setAttribute("aria-label", isOpen ? "Close navigation" : "Open navigation");
    });
  });
  document.querySelectorAll(".sidebar-nav a").forEach((link) => {
    link.addEventListener("click", () => link.closest(".dashboard").classList.remove("nav-open"));
  });
  document.querySelectorAll(".role-option").forEach((option) => {
    option.addEventListener("click", () => {
      document.querySelectorAll(".role-option").forEach((item) => item.classList.remove("selected"));
      option.classList.add("selected");
      const input = document.querySelector('select[name="role"]');
      if (input) input.value = option.dataset.role;
    });
  });
});
