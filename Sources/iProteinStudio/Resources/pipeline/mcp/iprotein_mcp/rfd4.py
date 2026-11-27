"""Typed RFD4 preflight shared by the native form and MCP clients."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from .common import StudioError, import_artifact, load_json, project_root, runtime_root, validate_slug
from .memory import memory_request
from .plans import _persist, _script_provenance


def contract(pipeline=None):
    path = (Path(pipeline) if pipeline else Path(__file__).resolve().parents[2]) / 'scripts/rfd4/contract.py'
    spec = importlib.util.spec_from_file_location('studio_rfd4_contract', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def prepare(output, request):
    root, output = runtime_root(), Path(output)
    # Desktop jobs already own an immutable bundle snapshot. CLI/MCP plans
    # retain their shipped pipeline before any input authoring as well.
    pipeline = output / '.studio_runtime/pipeline'
    if not pipeline.exists():
        from .code_snapshot import capture
        from .common import agent_root
        pipeline = Path(capture(root, agent_root() / 'code',
                                pipeline=Path(__file__).resolve().parents[2])['path'])
    if not (pipeline / 'scripts/rfd4_cli.py').is_file():
        raise StudioError('The saved RFD4 workflow snapshot is incomplete.')
    module = contract(pipeline)
    try:
        cfg = module.normalize(request)
        original = dict(cfg)
        module.fixed(output / 'requested_settings.json', original)
        inputs = []
        if cfg['source']:
            for name in ('target_prediction.json', 'target_prediction_config.json'):
                sidecar = Path(cfg['source']).parent / name
                if sidecar.is_file(): inputs.append(Path(import_artifact(str(sidecar))['path']))
        for key in ('source', 'target_msa', 'scaffold_msa'):
            if cfg[key] and cfg[key] not in ('empty', 'auto'):
                cfg[key] = import_artifact(cfg[key])['path']
                inputs.append(Path(cfg[key]))
        if cfg.get('ligand_conformer'):
            cfg['ligand_conformer']=import_artifact(cfg['ligand_conformer'])['path'];inputs.append(Path(cfg['ligand_conformer']))
        if cfg.get('ligand_conformers'):
            cfg['ligand_conformers']=[dict(row,path=import_artifact(row['path'])['path']) for row in cfg['ligand_conformers']]
            inputs += [Path(row['path']) for row in cfg['ligand_conformers']]
        cfg['starting_structures'] = [import_artifact(p)['path'] for p in cfg['starting_structures']]
        inputs += [Path(p) for p in cfg['starting_structures']]
        module.fixed(output / 'settings.json', cfg)
        python = root / 'venvs/NanoHunter_rfd4/bin/python'
        runner = pipeline / 'scripts/rfd4_cli.py'
        search = cfg['search'] != 'native' or cfg['assess_native'] or cfg['native_search'] or bool(cfg.get('motif_assessment'))
        engines = [] if cfg['starting_structures'] and not cfg['native_search'] else ['rfd4']
        required = [] if not engines else [python, root / 'components/rfd4/current/runtime.json']
        if cfg['starting_structures'] and cfg['task'] in ('protein','nanobody'):
            engines.append('rfd4')
            required += [python,root/'components/rfd4/current/runtime.json']
        if not cfg['starting_structures']:
            for sub in ('transformer', 'vae'):
                required.append(root / 'models/rfd4/diffusers' / sub / 'diffusion_pytorch_model.safetensors')
            required += sorted((root / 'models/rfd4/diffusers').rglob('*.json'))
        ligand_controller = cfg['task'] == 'ligand' and search and cfg['predictor'] != 'boltz'
        if ligand_controller and 'rfd4' not in engines:
            engines.append('rfd4')
            required += [python, root / 'components/rfd4/current/runtime.json']
        if cfg['native_search']:
            required += [root / 'models/rfd4/native' / name for name in ('model.safetensors', 'config.json')]
        if search:
            engines += ['boltz' if cfg['task'] == 'ligand' else cfg['predictor']]
            identity = module.predictor_identity(cfg['predictor'])
            engines[-1] = identity['engine']
            family = identity['runtime']
            required.append(root / f'venvs/NanoHunter_{family}/bin/python')
            if cfg['search'] != 'native':
                designer = cfg['sequence_model']
                engines += [designer]
                if designer == 'lasermpnn':
                    required += [root / 'venvs/NanoHunter_lasermpnn/bin/python',
                                 root / 'src/LASErMPNN/model_weights/laser_weights_0p1A_nothing_heldout.pt']
                elif designer == 'antifold':
                    required += [root / 'venvs/NanoHunter_antifold/bin/python',
                                 root / 'src/AntiFold/antifold/main.py', root / 'src/AntiFold/models/model.pt']
                else:
                    required += [root / 'venvs/NanoHunter_ligandmpnn/bin/python', root / 'src/LigandMPNN/run.py',
                             root / 'src/LigandMPNN/model_params' / {
                                 'solublempnn':'solublempnn_v_48_020.pt', 'proteinmpnn':'proteinmpnn_v_48_020.pt',
                                 'abmpnn':'abmpnn.pt', 'ligandmpnn':'ligandmpnn_v_32_010_25.pt'}[designer]]
            # The selected portable runtime's model directory is preserved by
            # runtime_view; fingerprint its model receipts and files as well.
            models = root / 'models' / {'boltz':'boltz2','esmfold2':'esmfold2','intellifold':'intellifold','protenix':'protenix','protenix_constraint':'protenix_constraint','openfold3_mlx':'openfold3'}[family]
            required += [p for p in models.rglob('*') if p.is_file()]
            if cfg['task'] == 'ligand' and cfg['predictor']=='boltz':
                required.append(root / 'models/boltz2/boltz2_aff.ckpt')
            if cfg['target_msa'] == 'auto' or cfg['scaffold_msa'] == 'auto':
                engines += ['boltz']
                required.append(root / 'venvs/NanoHunter_boltz/bin/boltz')
        for scaffold in dict.fromkeys(module.allocated_scaffolds(cfg)):
            if not scaffold: continue
            required += [root / 'examples/nanobody_scaffolds/structures' / (scaffold + '.pdb'),
                         root / 'examples/nanobody_scaffolds/structures/PROVENANCE.json', root / 'examples/nanobody_scaffolds/catalog.tsv']
            msa = root / 'examples/nanobody_scaffolds/msas' / scaffold / 'full_msa.a3m'
            if cfg['scaffold_msa']=='auto' and msa.is_file(): required.append(msa)
        for path in required + [runner]:
            if not path.is_file(): raise ValueError('Install the required RFD4/search component: ' + str(path))
        if not cfg['starting_structures']:
            receipt = output / 'preflight_completed.json'
            if receipt.exists(): module.verify(receipt)
            else:
                for action in ('author', 'audit'):
                    result = subprocess.run([str(python), '-B', str(runner), action, '--root', str(root),
                        '--config', str(output / 'settings.json'), '--output', str(output)],
                        capture_output=True, text=True, timeout=300 * max(1, len(set(module.allocated_scaffolds(cfg)))) * max(1, len(cfg.get('ligand_conformers') or [])) * max(1, len(cfg.get('length_plan') or [])))
                    (output / (action + '.log')).write_text(result.stdout + result.stderr)
                    if result.returncode: raise ValueError('RFD4 ' + action + ' failed: ' + result.stderr[-2000:])
                module.seal(receipt, dict(passed=True), [output / 'settings.json', output / 'annotated.cif',
                            output / 'condition_spec.json', output / 'feature_audit.json',
                            *list((output / 'length_inputs').rglob('*.*')),
                            *list((output / 'scaffold_inputs').rglob('*.*')),
                            *list((output / 'ligand_inputs').rglob('*.*')),
                            *([output / 'ligand_inputs.json'] if cfg.get('ligand_conformers') else []),
                            *([output / 'scaffold_inputs.json'] if cfg.get('scaffold_weights') else []),
                            *([output / 'length_inputs.json'] if cfg.get('length_plan') and not cfg.get('ligand_conformers') else []),
                            *[output / name for name in ('molecule.json', 'molecule.cif', 'reference.cif', 'protein_source.cif', 'framework_identity.json', 'target_identity.json', 'target_ligands.json', 'motif_context.json', 'motif_reference.json') if (output / name).is_file()]])
            inputs += [output / name for name in ('annotated.cif', 'condition_spec.json', 'feature_audit.json', 'preflight_completed.json')]
            inputs += [output / name for name in ('molecule.json', 'molecule.cif', 'reference.cif', 'protein_source.cif', 'framework_identity.json') if (output / name).is_file()]
        elif cfg['native_search']:
            receipt = output / 'preflight_completed.json'
            audits = [output / f'start_{i:05d}_audit.json' for i in range(cfg['count'])]
            if receipt.exists(): module.verify(receipt)
            else:
                result = subprocess.run([str(python), '-B', str(runner), 'audit-starts', '--root', str(root),
                    '--config', str(output / 'settings.json'), '--output', str(output)],
                    capture_output=True, text=True, timeout=300 * cfg['count'])
                (output / 'audit-starts.log').write_text(result.stdout + result.stderr)
                if result.returncode: raise ValueError('RFD4 imported input audit failed: ' + result.stderr[-2000:])
                module.seal(receipt, dict(passed=True), [output / 'settings.json', *cfg['starting_structures'], *audits])
            inputs += [receipt, *audits]
        # Native authoring already inspected the source graph. Reinterpreting its
        # generated-residue placeholders as an experimental structure is invalid.
        if cfg['task'] in ('protein','nanobody') and (cfg['starting_structures'] or cfg['annotated_input']):
            receipt=output/'context_completed.json'
            if receipt.exists():module.verify(receipt)
            else:
                result=subprocess.run([str(python),'-B',str(runner),'inspect-context','--root',str(root),'--config',str(output/'settings.json'),'--output',str(output)],capture_output=True,text=True,timeout=300*cfg['count'])
                (output/'context.log').write_text(result.stdout+result.stderr)
                if result.returncode:raise ValueError('Molecular context audit failed: '+result.stderr[-2000:])
                module.seal(receipt,dict(passed=True),[output/'context_audit.json',*list(output.glob('imported_*.*')),*[output/n for n in ('target_ligands.json','starting_assemblies.json') if (output/n).is_file()]])
            inputs += [receipt,output/'context_audit.json',*list(output.glob('imported_*.*'))]
        config = dict(settings=cfg, output=str(output), annotated_cif=str(output / 'annotated.cif'))
        if cfg.get('motif'):
            config['motif_context']=load_json(output/'motif_context.json')
            config['motif_reference']=str(output/'motif_reference.json')
            inputs += [output/'motif_context.json',output/'motif_reference.json']
        if (output/'starting_assemblies.json').is_file():
            config['starting_assemblies']=json.loads((output/'starting_assemblies.json').read_text())
            if not isinstance(config['starting_assemblies'],list) or len(config['starting_assemblies'])!=cfg['count'] or any(not isinstance(p,str) or not Path(p).is_file() for p in config['starting_assemblies']):raise ValueError('Imported assembly audit returned invalid structures.')
            inputs += [output/'starting_assemblies.json',*map(Path,config['starting_assemblies'])]
        if cfg.get('length_plan') and not cfg.get('ligand_conformers'):
            config['length_inputs'] = load_json(output / 'length_inputs.json')
            inputs += [output / 'length_inputs.json', *[p for p in (output / 'length_inputs').rglob('*') if p.is_file()]]
        if cfg.get('ligand_conformers'):
            config['ligand_inputs']=load_json(output/'ligand_inputs.json')
            inputs += [output/'ligand_inputs.json', *[p for p in (output/'ligand_inputs').rglob('*') if p.is_file()]]
        if cfg.get('scaffold_weights'):
            paths=load_json(output/'scaffold_inputs.json')
            config['scaffold_inputs']={}
            for scaffold,path in paths.items():
                folder=Path(path).parent
                info=dict(annotated_cif=path)
                identity=load_json(folder/'target_identity.json')
                info['target_sequences']={row['output_chain']:row['sequence'] for row in identity['chains']}
                info['target_native_chains']={row['output_chain']:row.get('native_chain',row['output_chain']) for row in identity['chains']}
                if (folder/'target_ligands.json').is_file(): info['target_ligands']=load_json(folder/'target_ligands.json')
                config['scaffold_inputs'][scaffold]=info
            inputs += [output/'scaffold_inputs.json', *[p for p in (output/'scaffold_inputs').rglob('*') if p.is_file()]]
        identity = output / 'target_identity.json'
        if cfg['task'] in ('protein', 'nanobody') and not identity.is_file():
            sys.path.insert(0, str(root / 'rfd3_scripts'))
            from protein_structure import read_protein_atoms
            expected = None
            for source in cfg['starting_structures'] or [output / 'annotated.cif']:
                sequences = {}
                for atom in read_protein_atoms(source):
                    if atom.atom == 'CA' and atom.chain != cfg['binder_chain']:
                        sequences[atom.chain] = sequences.get(atom.chain, '') + module.residue_letter(atom.residue)
                if not sequences: raise ValueError('Every input needs explicit target chains distinct from the binder.')
                if expected is not None and expected != sequences:
                    raise ValueError('Imported families must share the same target chains and sequences.')
                expected = sequences
            module.fixed(identity, dict(chains=[dict(sequence=seq, output_chain=c, native_chain=c) for c, seq in expected.items()]))
        if identity.is_file():
            target = load_json(identity)
            if 'chains' in target:
                config['target_sequences'] = {row['output_chain']: row['sequence'] for row in target['chains']}
                config['target_native_chains'] = {row['output_chain']: row.get('native_chain', row['output_chain']) for row in target['chains']}
            else:
                config['target_sequence'] = target['sequence']
            if len(config.get('target_sequences', {})) > 1 and cfg['target_msa'] not in ('auto', 'empty', ''):
                raise ValueError('Multiple target chains require automatic per-chain MSAs or explicit single-sequence mode.')
            inputs.append(identity)
        ligand_context=output/'target_ligands.json'
        if ligand_context.is_file():
            config['target_ligands']=load_json(ligand_context)
            inputs.append(ligand_context)
        if cfg.get('ligand_geometry') is not None:
            if 'rfd4' not in engines: engines.append('rfd4')
            if cfg['task']=='ligand':
                validation_python=root/'venvs/NanoHunter_boltz/bin/python' if (search or cfg['native_search']) and cfg['predictor']=='boltz' else python
                checked=subprocess.run([str(validation_python),'-B',str(pipeline/'scripts/ligand_geometry.py'),'validate',
                    '--smiles',cfg['ligand_smiles'],'--predictor',cfg['predictor'] if search or cfg['native_search'] else 'native',
                    '--policy',json.dumps(cfg['ligand_geometry'])],capture_output=True,text=True,timeout=90)
                if checked.returncode: raise ValueError('Ligand geometry preflight failed: '+checked.stderr[-2000:])
            elif not config.get('target_ligands') or len(config['target_ligands']['ligands'])!=1:
                raise ValueError('The geometry hit filter requires one explicitly retained ligand.')
            elif cfg['ligand_smiles'] != config['target_ligands']['ligands'][0]['smiles']:
                raise ValueError('Inspect and select the retained ligand again before configuring geometry atom indices.')
        module.fixed(output / 'rfd4_config.json', config)
        controller = python if not cfg['starting_structures'] or cfg['native_search'] or ligand_controller else root / (
            'venvs/NanoHunter_' + module.predictor_identity(cfg['predictor'])['runtime'] + '/bin/python')
        command = ['/usr/bin/caffeinate', '-dimsu', str(controller), '-B', str(root / 'scripts/rfd4_cli.py'), 'run', '--root', str(root),
                   '--config', str(output / 'rfd4_config.json'), '--output', str(output)]
        scripts = sorted((pipeline / 'scripts').rglob('*.py')) + sorted((pipeline / 'rfd3_scripts').rglob('*.py'))
        provenance = _script_provenance(list(dict.fromkeys(scripts + inputs + required +
                      [output / 'rfd4_config.json', output / 'requested_settings.json', output / 'settings.json'])))
        context = dict(request=cfg, supporting_engines=engines, pipeline_snapshot=str(pipeline),
                       prediction_budget=dict(maximum_structure_predictions=module.prediction_budget(cfg)),
                       scheduler=('active-time budget; sequential families; resident search within each family; atomic operation boundaries'
                                  if cfg['time_budget_minutes'] else 'resident stages; batch 1 generation; 25-family cycle waves; sequential CPU sequence design'))
        return dict(steps=[dict(command=command, cwd=str(root), stage='rfd4')], **context), provenance
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        raise StudioError(str(exc)) from exc


@memory_request
def plan(request):
    unknown = set(request) - {'project', 'run_name', 'request'}
    if unknown: raise StudioError('Unknown RFD4 plan fields: ' + ', '.join(sorted(unknown)))
    project = validate_slug(request.get('project', ''))
    name = validate_slug(request.get('run_name', ''), 'run name')
    output = project_root(project) / 'rfd4_runs' / name
    output.mkdir(parents=True, exist_ok=True)
    context, provenance = prepare(output, request.get('request', {}))
    normalized = dict(output=str(output), workflow='rfd4', **context)
    return _persist('desktop_rfd4', project, normalized, context['steps'][0]['command'],
                    'apple_gpu_exclusive', provenance)
