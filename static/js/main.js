function toggleDomains(id, button) {
  const panel = document.getElementById(id);
  const open = panel.hidden;
  panel.hidden = !open;
  button.innerHTML = open ? 'Hide domains <span>↑</span>' : 'View domains <span>↓</span>';
}
function filterCompanies() {
  const q = document.getElementById('companySearch').value.toLowerCase();
  document.querySelectorAll('.company-card').forEach(card => {
    card.style.display = card.dataset.company.includes(q) ? '' : 'none';
  });
}
function openApply(companyId, domainId, company, domain) {
  document.getElementById('modalCompanyId').value = companyId;
  document.getElementById('modalDomainId').value = domainId;
  document.getElementById('modalCompany').textContent = company;
  document.getElementById('modalDomain').textContent = domain;
  document.getElementById('applyModal').hidden = false;
  document.body.classList.add('modal-open');
}
function closeApply() {
  document.getElementById('applyModal').hidden = true;
  document.body.classList.remove('modal-open');
}
function showFileName(input) {
  document.getElementById('fileName').textContent = input.files.length ? input.files[0].name : 'No file selected';
}
document.addEventListener('keydown', e => { if (e.key === 'Escape' && document.getElementById('applyModal')) closeApply(); });
document.addEventListener('click', e => {
  const modal = document.getElementById('applyModal');
  if (modal && e.target === modal) closeApply();
});
