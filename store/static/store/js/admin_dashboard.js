(() => {
  const sidebar = document.getElementById('nav-sidebar');
  const filter = document.getElementById('nav-filter');

  if (!sidebar || !filter) {
    return;
  }

  const groups = Array.from(sidebar.querySelectorAll('.store-sidebar-group'));
  const applyFilter = () => {
    const query = filter.value.trim().toLocaleLowerCase();
    let hasMatch = false;

    groups.forEach((group) => {
      const links = Array.from(group.querySelectorAll('.store-nav-link'));
      let groupHasMatch = false;

      links.forEach((link) => {
        const matches = !query || link.textContent.toLocaleLowerCase().includes(query);
        link.hidden = !matches;
        groupHasMatch = groupHasMatch || matches;
      });

      group.hidden = !groupHasMatch;
      hasMatch = hasMatch || groupHasMatch;
    });

    filter.classList.toggle('no-results', Boolean(query) && !hasMatch);
  };

  filter.addEventListener('change', applyFilter);
  filter.addEventListener('input', applyFilter);
  filter.addEventListener('keyup', applyFilter);
})();
