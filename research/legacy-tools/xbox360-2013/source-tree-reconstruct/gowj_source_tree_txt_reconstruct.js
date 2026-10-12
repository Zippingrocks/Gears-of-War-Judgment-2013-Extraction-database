const fs = require('fs');
const path = require('path');

const DEFAULT_TARGET =
  'C:\\Users\\Bilbo\\Downloads\\New folder\\Gears of War Judgement Source tree empty';

const targetRoot = path.resolve(process.argv[2] || DEFAULT_TARGET);
const evidenceRoot = path.join(targetRoot, 'UnrealEngine3-Jack');
const outputRoot = path.join(targetRoot, 'GOWJ_src_txt');

const scanExtensions = new Set([
  '.pdb',
  '.xdb',
  '.xex',
  '.exe',
  '.dll',
  '.config',
  '.xml',
  '.properties',
  '.txt',
]);

const sourceExtensionRe =
  /\.(?:c|cc|cpp|cxx|h|hh|hpp|hxx|inl|cs|xaml|resx|settings|config|sln|vcproj|vcxproj|props|targets|xml|ini|uc|uci|usf|ush|hlsl|bat|cmd|ps1|py|pl|txt|rc)$/i;

const absolutePathRe =
  /[A-Za-z]:[\\/][^\r\n"'<>|*?]+?\.(?:c|cc|cpp|cxx|h|hh|hpp|hxx|inl|cs|xaml|resx|settings|config|sln|vcproj|vcxproj|props|targets|xml|ini|uc|uci|usf|ush|hlsl|bat|cmd|ps1|py|pl|txt|rc)\b/gi;

function walk(dir, predicate, out = []) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const fullPath = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      walk(fullPath, predicate, out);
    } else if (!predicate || predicate(fullPath)) {
      out.push(fullPath);
    }
  }
  return out;
}

function cleanEvidencePath(value) {
  return value
    .replace(/\//g, '\\')
    .replace(/[\x00-\x1f].*$/g, '')
    .replace(/["'<>|]/g, '')
    .trim();
}

function canonicalizeEvidencePath(value) {
  const cleaned = cleanEvidencePath(value);
  const lower = cleaned.toLowerCase();

  // Some binary string runs fuse two absolute paths together. When that happens,
  // keep the last clear branch root so the generated tree remains a valid path.
  const jackMarker = '\\unrealengine3-jack\\';
  const firstJack = lower.indexOf(jackMarker);
  const lastJack = lower.lastIndexOf(jackMarker);
  if (firstJack >= 0 && lastJack > firstJack) {
    return `UnrealEngine3-Jack\\${cleaned.slice(lastJack + jackMarker.length)}`;
  }

  const ue3Marker = '\\unrealengine3\\';
  const firstUe3 = lower.indexOf(ue3Marker);
  const lastUe3 = lower.lastIndexOf(ue3Marker);
  if (firstUe3 >= 0 && lastUe3 > firstUe3) {
    return `UnrealEngine3\\${cleaned.slice(lastUe3 + ue3Marker.length)}`;
  }

  return cleaned;
}

function isAbsoluteWindowsPath(value) {
  return /^[A-Za-z]:\\/.test(value);
}

function normalizeKey(value) {
  return canonicalizeEvidencePath(value).toLowerCase();
}

function addPath(bucket, value, evidenceFile, evidenceKind) {
  const cleaned = canonicalizeEvidencePath(value);
  if (!sourceExtensionRe.test(cleaned)) return;

  const key = normalizeKey(cleaned);
  if (!bucket.has(key)) {
    bucket.set(key, {
      originalPath: cleaned,
      evidence: new Map(),
    });
  }

  const item = bucket.get(key);
  const existing = item.evidence.get(evidenceFile) || new Set();
  existing.add(evidenceKind);
  item.evidence.set(evidenceFile, existing);
}

function bucketForPath(buckets, value) {
  const lower = canonicalizeEvidencePath(value).toLowerCase();
  if (lower.startsWith('unrealengine3-jack\\') || lower.includes('\\unrealengine3-jack\\')) {
    return buckets.internal;
  }
  if (lower.startsWith('unrealengine3\\') || lower.includes('\\unrealengine3\\')) {
    return buckets.relatedBaseUe3;
  }
  if (lower.includes('\\xenon\\xdk-main')) return buckets.xboxXdk;
  if (lower.includes('\\vctools\\crt_bld\\')) return buckets.visualCppCrt;
  if (lower.includes('microsoft sdks') || lower.includes('microsoft visual studio')) {
    return buckets.windowsSdkVs;
  }
  return buckets.otherExternal;
}

function addAnyPath(buckets, value, evidenceFile, evidenceKind) {
  addPath(bucketForPath(buckets, value), value, evidenceFile, evidenceKind);
}

function extractPathsFromEvidenceFile(filePath, buckets, scannedFiles) {
  const relativeEvidence = path.relative(evidenceRoot, filePath).replace(/\//g, '\\');
  const bytes = fs.readFileSync(filePath);
  const text = bytes.toString('latin1');
  scannedFiles.push({ relativePath: relativeEvidence, bytes: bytes.length });

  const tokens = text.split(/\x00+/).filter((token) => token && token.length < 2000);

  for (let index = 0; index < tokens.length; index += 1) {
    const token = tokens[index];

    if (/^[A-Za-z]:[\\/]/.test(token)) {
      let match;
      while ((match = absolutePathRe.exec(token))) {
        addAnyPath(buckets, match[0], relativeEvidence, 'absolute path string');
      }
    }

    // Xbox .xdb records commonly store compile units as:
    // cwd\0<directory>\0 ... src\0<relative source>\0 pdb\0...
    if (token === 'cwd' && index + 1 < tokens.length) {
      const cwd = cleanEvidencePath(tokens[index + 1]);
      if (!isAbsoluteWindowsPath(cwd)) continue;

      for (let j = index + 2; j < Math.min(index + 30, tokens.length); j += 1) {
        if (tokens[j] === 'cwd') break;
        if (tokens[j] === 'src' && tokens[j + 1]) {
          const source = cleanEvidencePath(tokens[j + 1]);
          if (sourceExtensionRe.test(source)) {
            const fullSource = path.win32.normalize(path.win32.join(cwd, source));
            addAnyPath(buckets, fullSource, relativeEvidence, 'cwd/src compile record');
          }
        }
      }
    }
  }
}

function relativeFromInternalRoot(originalPath) {
  const normalized = cleanEvidencePath(originalPath);
  const lower = normalized.toLowerCase();
  const directMarker = 'unrealengine3-jack\\';
  if (lower.startsWith(directMarker)) {
    return normalized.slice(directMarker.length).replace(/^\\+/, '');
  }

  const marker = '\\unrealengine3-jack\\';
  const markerIndex = lower.lastIndexOf(marker);
  if (markerIndex < 0) return null;
  const relativePath = normalized.slice(markerIndex + marker.length).replace(/^\\+/, '');
  if (/[<>:"|?*]/.test(relativePath)) return null;
  return relativePath;
}

function txtPathForInternalSource(originalPath) {
  const relativePath = relativeFromInternalRoot(originalPath);
  if (!relativePath) return null;
  return path.join(outputRoot, 'UnrealEngine3-Jack', `${relativePath}.txt`);
}

function ensureDir(filePath) {
  fs.mkdirSync(path.dirname(filePath), { recursive: true });
}

function evidenceLines(item) {
  return Array.from(item.evidence.entries())
    .sort((a, b) => a[0].localeCompare(b[0]))
    .map(([evidenceFile, kinds]) => `- ${evidenceFile} (${Array.from(kinds).sort().join(', ')})`);
}

function mergedEvidenceLines(items) {
  const merged = new Map();
  for (const item of items) {
    for (const [evidenceFile, kinds] of item.evidence.entries()) {
      const existing = merged.get(evidenceFile) || new Set();
      for (const kind of kinds) existing.add(kind);
      merged.set(evidenceFile, existing);
    }
  }

  return Array.from(merged.entries())
    .sort((a, b) => a[0].localeCompare(b[0]))
    .map(([evidenceFile, kinds]) => `- ${evidenceFile} (${Array.from(kinds).sort().join(', ')})`);
}

function writeTextFile(filePath, body) {
  ensureDir(filePath);
  fs.writeFileSync(filePath, body, 'utf8');
}

function materializeInternalPlaceholders(internalPaths) {
  const groups = new Map();

  for (const item of internalPaths) {
    const destination = txtPathForInternalSource(item.originalPath);
    if (!destination) continue;

    const key = destination.toLowerCase();
    if (!groups.has(key)) {
      groups.set(key, {
        destination,
        relativeDestination: path.relative(outputRoot, destination).replace(/\//g, '\\'),
        items: [],
      });
    }
    groups.get(key).items.push(item);
  }

  const generated = [];

  for (const group of Array.from(groups.values()).sort((a, b) =>
    a.relativeDestination.localeCompare(b.relativeDestination),
  )) {
    const originalPaths = Array.from(new Set(group.items.map((item) => item.originalPath))).sort();
    const originalFileName = path.win32.basename(originalPaths[0]);
    const body = [
      `Original inferred source file: ${originalFileName}`,
      'Original path records:',
      ...originalPaths.map((originalPath) => `- ${originalPath}`),
      '',
      'This is a placeholder text file. The prototype build did not include this source file contents.',
      'This file exists here to represent the source tree shape inferred from debug/build artifacts.',
      '',
      'Evidence artifacts:',
      ...mergedEvidenceLines(group.items),
      '',
    ].join('\n');

    writeTextFile(group.destination, body);
    generated.push(group);
  }

  return generated;
}

function countBy(items, fn) {
  const counts = new Map();
  for (const item of items) {
    const key = fn(item) || '(unknown)';
    counts.set(key, (counts.get(key) || 0) + 1);
  }
  return Array.from(counts.entries()).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
}

function internalCategory(item) {
  const relativePath = relativeFromInternalRoot(item.originalPath) || '';
  const parts = relativePath.split('\\');
  if (parts[0].toLowerCase() === 'development') return `Development\\${parts[1] || ''}`;
  return parts[0] || '(root)';
}

function extensionOfEvidencePath(item) {
  return path.win32.extname(item.originalPath).toLowerCase() || '(none)';
}

function formatCounts(title, counts) {
  return [
    title,
    ...counts.map(([name, count]) => `${String(count).padStart(5, ' ')}  ${name}`),
    '',
  ].join('\n');
}

function renderTree(paths, maxLines = 1200) {
  const root = {};
  for (const value of paths) {
    const relativePath = relativeFromInternalRoot(value.originalPath);
    if (!relativePath) continue;
    const parts = relativePath.split('\\');
    let cursor = root;
    for (const part of parts) {
      cursor.children ||= new Map();
      if (!cursor.children.has(part)) cursor.children.set(part, {});
      cursor = cursor.children.get(part);
    }
  }

  const lines = ['UnrealEngine3-Jack'];
  function visit(node, depth) {
    if (!node.children || lines.length >= maxLines) return;
    const entries = Array.from(node.children.entries()).sort((a, b) => a[0].localeCompare(b[0]));
    for (const [name, child] of entries) {
      if (lines.length >= maxLines) break;
      lines.push(`${'  '.repeat(depth)}${name}${child.children ? '\\' : '.txt'}`);
      visit(child, depth + 1);
    }
  }
  visit(root, 1);
  if (lines.length >= maxLines) lines.push(`... truncated at ${maxLines} lines; see manifest for full list.`);
  return lines.join('\n') + '\n';
}

function writeManifest(filePath, items, destinationForItem) {
  const lines = [
    'original_path\treconstructed_txt_path\tevidence_count\tevidence_files',
    ...items.map((item) => {
      const evidenceFiles = Array.from(item.evidence.keys()).sort();
      return [
        item.originalPath,
        destinationForItem ? destinationForItem(item) : '',
        evidenceFiles.length,
        evidenceFiles.join('; '),
      ].join('\t');
    }),
  ];
  writeTextFile(filePath, lines.join('\n') + '\n');
}

function summarizeRuntimeContent() {
  const files = walk(evidenceRoot);
  const byExtension = countBy(
    files.map((filePath) => ({ originalPath: filePath })),
    (item) => path.extname(item.originalPath).toLowerCase() || '(none)',
  );

  const topLevel = countBy(
    files.map((filePath) => path.relative(evidenceRoot, filePath).replace(/\//g, '\\')),
    (relativePath) => relativePath.split('\\')[0],
  );

  const configPath = path.join(
    evidenceRoot,
    'GearGame',
    'Config',
    'UnrealFrontend.DefaultProfiles',
    'Gears 360.xml',
  );
  const buildPropertiesPath = path.join(evidenceRoot, 'Binaries', 'build.properties');
  const dvdLayoutPath = path.join(evidenceRoot, 'GearGame', 'Build', 'Xbox360', 'UnrealDVDLayout.Project.xml');

  const buildProperties = fs.existsSync(buildPropertiesPath)
    ? fs.readFileSync(buildPropertiesPath, 'utf8').trim()
    : '(missing)';

  const profileText = fs.existsSync(configPath) ? fs.readFileSync(configPath, 'utf8') : '';
  const selectedGame = (profileText.match(/<mSelectedGameName>(.*?)<\/mSelectedGameName>/) || [])[1] || '(not found)';
  const targetPlatform = (profileText.match(/<mTargetPlatformType>(.*?)<\/mTargetPlatformType>/) || [])[1] || '(not found)';
  const scriptConfig = (profileText.match(/<mScriptConfiguration>(.*?)<\/mScriptConfiguration>/) || [])[1] || '(not found)';
  const launchConfig = (profileText.match(/<mLaunchConfiguration>(.*?)<\/mLaunchConfiguration>/) || [])[1] || '(not found)';
  const commandletConfig = (profileText.match(/<mCommandletConfiguration>(.*?)<\/mCommandletConfiguration>/) || [])[1] || '(not found)';

  const dvdText = fs.existsSync(dvdLayoutPath) ? fs.readFileSync(dvdLayoutPath, 'utf16le') : '';
  const groupNames = Array.from(dvdText.matchAll(/GroupName="([^"]+)"/g)).map((match) => match[1]);
  const uniqueGroupNames = Array.from(new Set(groupNames)).sort();

  return [
    'Runtime/build evidence from extracted prototype',
    '==============================================',
    '',
    'Build properties:',
    buildProperties,
    '',
    'UnrealFrontend profile:',
    `- selected game: ${selectedGame}`,
    `- target platform: ${targetPlatform}`,
    `- script configuration: ${scriptConfig}`,
    `- launch configuration: ${launchConfig}`,
    `- commandlet configuration: ${commandletConfig}`,
    '',
    formatCounts('Extracted file counts by extension:', byExtension),
    formatCounts('Extracted files by top-level directory:', topLevel),
    'UnrealDVDLayout group names:',
    ...uniqueGroupNames.map((name) => `- ${name}`),
    '',
  ].join('\n');
}

function writeReports(buckets, internalItems, generated, scannedFiles) {
  const externalBuckets = [
    ['related_base_unrealengine3', buckets.relatedBaseUe3],
    ['xbox_xdk', buckets.xboxXdk],
    ['visual_cpp_crt', buckets.visualCppCrt],
    ['windows_sdk_visual_studio', buckets.windowsSdkVs],
    ['other_external', buckets.otherExternal],
  ];

  const internalCounts = [
    formatCounts('Internal paths by source area:', countBy(internalItems, internalCategory)),
    formatCounts('Internal paths by extension:', countBy(internalItems, extensionOfEvidencePath)),
  ].join('\n');

  const externalCounts = externalBuckets
    .map(([name, bucket]) => `${String(bucket.size).padStart(5, ' ')}  ${name}`)
    .join('\n');

  writeTextFile(
    path.join(outputRoot, '00_README.txt'),
    [
      'Gears of War Judgment source tree text reconstruction',
      '=====================================================',
      '',
      `Evidence source: ${evidenceRoot}`,
      `Generated output: ${outputRoot}`,
      '',
      'What this is:',
      '- A .txt-only placeholder tree for source files named by the prototype build artifacts.',
      '- Each placeholder represents a missing source file by filename and inferred original path.',
      '- Placeholder content records which PDB/XDB/config artifact named that path.',
      '',
      'What this is not:',
      '- It is not recovered source code.',
      '- It does not prove file contents, only file paths and source tree shape.',
      '',
      'Strongest findings:',
      '- The internal branch/root repeatedly appears as UnrealEngine3-Jack.',
      '- The missing source side of the tree is mainly UnrealEngine3-Jack\\Development.',
      '- PDBs/XDBs preserve Development\\Src, Development\\Tools, and Development\\External paths.',
      '- The shipped GearGame\\Script and GearGame\\ScriptFinalRelease folders contain only DO_NOT_DELETE.txt.',
      '- Xbox360 game PDB/XDB files also contain many external Xbox XDK and compiler/SDK paths.',
      '',
      `Internal source path records: ${internalItems.length}`,
      `Unique internal placeholder .txt files generated: ${generated.length}`,
      `Evidence files scanned: ${scannedFiles.length}`,
      '',
      'External/reference path counts:',
      externalCounts,
      '',
      'Key reports:',
      '- 01_internal_source_paths_manifest.txt',
      '- 02_external_reference_paths_manifest.txt',
      '- 03_source_tree_overview.txt',
      '- 04_runtime_build_evidence.txt',
      '- 05_evidence_artifacts_scanned.txt',
      '',
    ].join('\n'),
  );

  writeManifest(
    path.join(outputRoot, '01_internal_source_paths_manifest.txt'),
    internalItems,
    (item) => {
      const destination = txtPathForInternalSource(item.originalPath);
      return destination ? path.relative(outputRoot, destination).replace(/\//g, '\\') : '';
    },
  );

  const externalLines = ['bucket\toriginal_path\tevidence_count\tevidence_files'];
  for (const [name, bucket] of externalBuckets) {
    const items = Array.from(bucket.values()).sort((a, b) => a.originalPath.localeCompare(b.originalPath));
    for (const item of items) {
      const evidenceFiles = Array.from(item.evidence.keys()).sort();
      externalLines.push([name, item.originalPath, evidenceFiles.length, evidenceFiles.join('; ')].join('\t'));
    }
  }
  writeTextFile(path.join(outputRoot, '02_external_reference_paths_manifest.txt'), externalLines.join('\n') + '\n');

  writeTextFile(
    path.join(outputRoot, '03_source_tree_overview.txt'),
    [
      'Inferred internal source tree overview',
      '======================================',
      '',
      internalCounts,
      'Tree preview:',
      renderTree(internalItems),
    ].join('\n'),
  );

  writeTextFile(path.join(outputRoot, '04_runtime_build_evidence.txt'), summarizeRuntimeContent());

  const scannedLines = [
    'relative_artifact_path\tbytes',
    ...scannedFiles
      .sort((a, b) => a.relativePath.localeCompare(b.relativePath))
      .map((file) => `${file.relativePath}\t${file.bytes}`),
  ];
  writeTextFile(path.join(outputRoot, '05_evidence_artifacts_scanned.txt'), scannedLines.join('\n') + '\n');
}

function main() {
  if (!fs.existsSync(evidenceRoot)) {
    throw new Error(`Evidence root not found: ${evidenceRoot}`);
  }

  if (fs.existsSync(outputRoot)) {
    throw new Error(`Output already exists, refusing to overwrite: ${outputRoot}`);
  }

  const buckets = {
    internal: new Map(),
    relatedBaseUe3: new Map(),
    xboxXdk: new Map(),
    visualCppCrt: new Map(),
    windowsSdkVs: new Map(),
    otherExternal: new Map(),
  };

  const evidenceFiles = walk(evidenceRoot, (filePath) =>
    scanExtensions.has(path.extname(filePath).toLowerCase()),
  );
  const scannedFiles = [];

  for (const filePath of evidenceFiles) {
    extractPathsFromEvidenceFile(filePath, buckets, scannedFiles);
  }

  const internalItems = Array.from(buckets.internal.values()).sort((a, b) =>
    a.originalPath.localeCompare(b.originalPath),
  );
  const generated = materializeInternalPlaceholders(internalItems);
  writeReports(buckets, internalItems, generated, scannedFiles);

  console.log(`Found ${internalItems.length} internal source path records.`);
  console.log(`Generated ${generated.length} unique internal source placeholder .txt files.`);
  console.log(`Output: ${outputRoot}`);
  console.log(`Scanned ${scannedFiles.length} evidence files.`);
}

main();
