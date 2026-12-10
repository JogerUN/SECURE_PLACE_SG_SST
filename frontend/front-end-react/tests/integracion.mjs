// Ejecutar sólo contra un entorno de prueba: crea registros y firma un acta sintética.
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { randomUUID, generateKeyPairSync, sign } from 'node:crypto';
import { chromium } from 'playwright-core';

const { E2E_BASE_URL, E2E_CREDENTIALS_FILE, CHROME_BIN } = process.env;
if (!E2E_BASE_URL || !E2E_CREDENTIALS_FILE || !CHROME_BIN)
  throw new Error('Configure E2E_BASE_URL, E2E_CREDENTIALS_FILE y CHROME_BIN en un entorno de prueba.');
const accounts = JSON.parse(await readFile(E2E_CREDENTIALS_FILE, 'utf8'));
const browser = await chromium.launch({ executablePath: CHROME_BIN, headless: true });
const context = await browser.newContext({ locale: 'es-CO', timezoneId: 'America/Bogota' });
const page = await context.newPage();
page.setDefaultTimeout(12000);
const exceptions = [];
page.on('pageerror', (e) => exceptions.push(e.message));
const marker = randomUUID().slice(0, 8);
const button = (name) => page.getByRole('button', { name, exact: true });
const click = (name) => button(name).click();
const label = (name) => page.getByLabel(name);
const changed = async (method, path, action) => {
  const wait = page.waitForResponse(
    (r) => r.request().method() === method && new URL(r.url()).pathname === '/api/v1' + path,
  );
  const [r] = await Promise.all([wait, action()]);
  assert.ok(r.ok(), method + ' ' + path + ' devolvió ' + r.status());
  return r.status() === 204 ? null : r.json();
};
async function login(role) {
  await label('Correo electrónico').fill(accounts[role].email);
  await label('Contraseña').fill(accounts[role].password);
  await click('Ingresar');
  await page.getByRole('heading', { name: 'Panel de control', exact: true }).waitFor();
}
async function logout() {
  await click('Salir');
  await page.getByRole('heading', { name: 'Iniciar sesión' }).waitFor();
}
try {
  await page.goto(E2E_BASE_URL, { waitUntil: 'domcontentloaded' });
  assert.equal(await page.getByRole('navigation').count(), 0);
  await login('employee');
  assert.equal(await button('Empleados').count(), 0);
  await click('Autorreporte');
  await click('Radicar autorreporte');
  await label('Clasificación').fill('Prueba E2E');
  await label('Ubicación').fill('Sala de ensayo');
  await label('Descripción').fill('Registro sintético ' + marker);
  await label('Fecha y hora (Bogotá)').fill('2026-12-10T12:00');
  const report = await changed('POST', '/autorreportes', () => click('Enviar reporte'));
  await page.getByRole('heading', { name: new RegExp(report.reference) }).waitFor();
  await page.reload({ waitUntil: 'domcontentloaded' });
  await click('Autorreporte');
  await page.getByText('Registro sintético ' + marker, { exact: true }).waitFor();
  await logout();
  await login('copasst_member');
  await click('Autorreporte');
  await page.getByText('Sin autorreportes registrados.').waitFor();
  await logout();
  await login('admin');
  await page.getByText('Empleados registrados', { exact: true }).waitFor();
  await click('Autorreporte');
  const card = page
    .getByRole('article')
    .filter({ has: page.getByRole('heading', { name: new RegExp(report.reference) }) });
  await card.getByText('Revisar caso').click();
  await card.getByLabel('Justificación').fill('Verificación sintética');
  await card.getByLabel('Estado').selectOption('closed');
  await changed('PATCH', '/autorreportes/' + report.id + '/decision', () =>
    card.getByRole('button', { name: 'Guardar decisión' }).click(),
  );
  await click('Empleados');
  await label('Buscar por nombre, cédula o cargo').fill('DEMO');
  await page.getByRole('button', { name: 'Persona employee' }).click();
  await page.getByRole('heading', { name: 'Salud ocupacional' }).waitFor();
  await click('Reuniones COPASST');
  await click('Agendar reunión');
  for (const [k, v] of Object.entries({
    Título: 'Sesión ' + marker,
    Tema: 'Comité de prueba',
    Modalidad: 'Presencial',
    'Lugar o enlace': 'Sala de ensayo',
    'Orden del día': 'Revisar el acta sintética',
    'Inicio (Bogotá)': '2026-12-09T10:00',
    'Fin (Bogotá)': '2026-12-09T11:00',
  }))
    await label(k).fill(v);
  const meeting = await changed('POST', '/reuniones', () => click('Guardar convocatoria'));
  await page
    .getByRole('article')
    .filter({ has: page.getByRole('heading', { name: meeting.title }) })
    .getByRole('button', { name: 'Ver reunión' })
    .click();
  const attendeeForm = page.locator('form').filter({ hasText: 'Prueba copasst_member' });
  await attendeeForm.locator('select').selectOption('yes');
  await attendeeForm.getByRole('button', { name: 'Guardar asistencia' }).click();
  await page.getByText(/1 presentes de/).waitFor();
  await click('Registrar verificación de quórum');
  await page.getByText('Verificación de quórum registrada.').waitFor();
  await click('Actas');
  await click('Crear borrador manual');
  await label('Reunión').selectOption(String(meeting.id));
  await label('Contenido').fill('Acta de prueba de integración ' + marker);
  const minutes = await changed('POST', '/reuniones/actas', () => click('Crear acta'));
  const path = '/reuniones/actas/' + minutes.id;
  await changed('PATCH', path, () => click('Guardar para revisión'));
  await changed('POST', path + '/aprobar', () => click('Aprobar texto guardado'));
  await changed('POST', path + '/oficial/preparar', () =>
    click('Preparar expediente y solicitar firmas'),
  );
  await logout();
  await login('copasst_member');
  await click('Notificaciones');
  const read = page.getByRole('button', { name: 'Marcar leída' });
  await read.first().click();
  await click('Notificaciones');
  await click('Actas');
  const own = page
    .getByRole('article')
    .filter({
      has: page.getByRole('heading', {
        name: 'Acta ' + minutes.id + ' · Reunión ' + meeting.id,
        exact: true,
      }),
    });
  await own.getByRole('button', { name: 'Abrir acta' }).click();
  await click('Ver páginas del acta');
  await page.getByAltText('Acta oficial, página 1').waitFor();
  const pair = generateKeyPairSync('ed25519'),
    pub = pair.publicKey.export({ type: 'spki', format: 'der' }).subarray(-32).toString('hex');
  await page.getByText('Registrar clave pública de firma', { exact: true }).click();
  await label('Clave pública Ed25519 (hex)').fill(pub);
  const enroll = await page
    .locator('pre')
    .filter({ hasText: 'Secure Place COPASST/key/v1' })
    .textContent();
  await label('Prueba firmada (hex)').fill(
    sign(null, Buffer.from(enroll), pair.privateKey).toString('hex'),
  );
  await label('Contraseña actual').fill(accounts.copasst_member.password);
  await changed('POST', '/reuniones/firmas/claves', () => click('Registrar clave'));
  await page.getByText('Firmar esta edición', { exact: true }).click();
  const message = await page.locator('pre').filter({ hasText: 'pdf_sha256=' }).textContent();
  await label('Clave pública (hex)').fill(pub);
  await label('Firma Ed25519 (hex)').fill(
    sign(null, Buffer.from(message), pair.privateKey).toString('hex'),
  );
  await changed('POST', path + '/oficial/firmas', () => click('Registrar mi firma'));
  await logout();
  await login('admin');
  await click('Actas');
  await own.getByRole('button', { name: 'Abrir acta' }).click();
  await changed('POST', path + '/oficial/formalizar', () => click('Formalizar acta'));
  const [download] = await Promise.all([page.waitForEvent('download'), click('Descargar expediente')]);
  assert.ok(download.suggestedFilename().endsWith('.zip'));
  await logout();
  assert.deepEqual(exceptions, []);
  console.log(
    'OK: sesión, roles, dashboard, radicación, persistencia, aislamiento, directorio, reunión, asistencia, revisión, firma y descarga.',
  );
} finally {
  await browser.close();
}
