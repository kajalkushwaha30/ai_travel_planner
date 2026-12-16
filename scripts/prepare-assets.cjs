// Retrieve licensed photographs and retain their source metadata for attribution.
const fs = require('node:fs/promises');
const path = require('node:path');

const photographs = {
  jaipur: 'File:Hawa Mahal, Jaipur, India.jpg',
  udaipur: 'File:City Palace by lake Pichola, Udaipur.jpg',
  goa: 'File:Baga Beach, Goa.jpg',
  varanasi: 'File:Munshi Ghat in Varanasi.jpg',
  manali: 'File:Kullu Valley, Beas River near Manali, India.jpg',
  prayagraj: 'File:New Yamuna bridge, Allahabad.jpg',
};

async function main() {
  const directory = path.join(__dirname, '../travel_planner/static/images');
  await fs.mkdir(directory, { recursive: true });
  const credits = {};
  for (const [name, title] of Object.entries(photographs)) {
    const query = new URLSearchParams({
      action: 'query', format: 'json', prop: 'imageinfo',
      iiprop: 'url|extmetadata', iiurlwidth: '1000', titles: title,
    });
    const response = await fetch('https://commons.wikimedia.org/w/api.php?' + query, {
      headers: { 'User-Agent': 'AI-Travel-Planner-AcademicProject/1.0 (destination photographs)' },
      signal: AbortSignal.timeout(30000),
    });
    if (!response.ok) throw Error(`Metadata request failed: ${response.status}`);
    const page = Object.values((await response.json()).query.pages)[0];
    const info = page.imageinfo?.[0];
    if (!info) throw Error(`Image not found: ${title}`);
    const metadata = info.extmetadata;
    const license = metadata.LicenseShortName?.value || '';
    if (!/CC BY|CC0|Public domain/i.test(license)) throw Error(`Review license: ${title} ${license}`);
    const image = await fetch(info.thumburl || info.url, { signal: AbortSignal.timeout(30000) });
    if (!image.ok || !image.headers.get('content-type')?.startsWith('image/')) {
      throw Error(`Image request failed: ${title} ${image.status}`);
    }
    await fs.writeFile(path.join(directory, name + '.jpg'), Buffer.from(await image.arrayBuffer()));
    credits[name] = {
      title: title.replace('File:', ''), source: info.descriptionurl,
      artist: metadata.Artist?.value || 'See source page',
      license, license_url: metadata.LicenseUrl?.value || '',
      changes: 'Resized thumbnail; displayed with a CSS crop. No content edits.',
    };
    console.log(`${name}: ${license}`);
  }
  await fs.writeFile(path.join(directory, 'credits.json'), JSON.stringify(credits, null, 2) + '\n');
}

main().catch(error => { console.error(error.message); process.exitCode = 1; });
