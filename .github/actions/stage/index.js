import * as core from '@actions/core';
import * as io from '@actions/io';
import * as exec from '@actions/exec';
import { DefaultArtifactClient } from '@actions/artifact';
import * as glob from '@actions/glob';

const BUILD_TIMEOUT_EXIT_CODE = 124;

async function upload(artifact, name, files, root) {
    for (let i = 0; i < 5; ++i) {
        try {
            await artifact.deleteArtifact(name);
        } catch (e) {
            // ignored
        }
        try {
            await artifact.uploadArtifact(name, files, root, {retentionDays: 4, compressionLevel: 0});
            return;
        } catch (e) {
            console.error(`Upload artifact failed: ${e}`);
            // Wait 10 seconds between the attempts
            await new Promise(r => setTimeout(r, 10000));
        }
    }
    throw new Error(`Couldn't upload ${name}`);
}

async function run() {
    process.on('SIGINT', function() {
    })
    const finished = core.getBooleanInput('finished', {required: true});
    const from_artifact = core.getBooleanInput('from_artifact', {required: true});
    const x86 = core.getBooleanInput('x86', {required: false})
    const arm = core.getBooleanInput('arm', {required: false})
    console.log(`finished: ${finished}, artifact: ${from_artifact}`);
    if (finished) {
        core.setOutput('finished', true);
        return;
    }

    const artifact = new DefaultArtifactClient();
    // Each stage saves under its own name: build-artifact-x86-3 comes from the job build-3.
    const stage = Number(/^build-(\d+)$/.exec(process.env.GITHUB_JOB)?.[1]);
    if (!stage)
        throw new Error(`Unexpected job name: ${process.env.GITHUB_JOB}`);
    const artifactPrefix = x86 ? 'build-artifact-x86' : (arm ? 'build-artifact-arm' : 'build-artifact');
    const artifactName = `${artifactPrefix}-${stage}`;
    const previousArtifactName = `${artifactPrefix}-${stage - 1}`;

    if (from_artifact) {
        await exec.exec(process.execPath, [`${import.meta.dirname}\\download.js`, previousArtifactName,
            'C:\\ungoogled-chromium-windows\\build']);
        await exec.exec('7z', ['x', 'C:\\ungoogled-chromium-windows\\build\\artifacts.zip',
            '-oC:\\ungoogled-chromium-windows\\build', '-y']);
        await io.rmRF('C:\\ungoogled-chromium-windows\\build\\artifacts.zip');
    }

    const args = ['build.py', '--ci', '-j', '4']
    if (x86)
        args.push('--x86')
    if (arm)
        args.push('--arm')
    await exec.exec('python', ['-m', 'pip', 'install', 'httplib2==0.22.0', 'clang==21.1.7'], {
        cwd: 'C:\\ungoogled-chromium-windows',
        ignoreReturnCode: true
    });
    const retCode = await exec.exec('python', args, {
        cwd: 'C:\\ungoogled-chromium-windows',
        ignoreReturnCode: true
    });
    if (retCode === 0) {
        core.setOutput('finished', true);
        const globber = await glob.create('C:\\ungoogled-chromium-windows\\build\\sora-browser*\n' +
            // The tests drive the browser with it.
            'C:\\ungoogled-chromium-windows\\build\\src\\out\\Default\\chromedriver.exe',
            {matchDirectories: false});
        let packageList = await globber.glob();
        const finalArtifactName = x86 ? 'chromium-x86' : (arm ? 'chromium-arm' : 'chromium');
        await upload(artifact, finalArtifactName, packageList,
            'C:\\ungoogled-chromium-windows\\build');
    } else if (retCode === BUILD_TIMEOUT_EXIT_CODE) {
        await new Promise(r => setTimeout(r, 5000));
        const zipCode = await exec.exec('7z', ['a', '-tzip', 'C:\\ungoogled-chromium-windows\\artifacts.zip',
            'C:\\ungoogled-chromium-windows\\build\\src', '-mx=3', '-mtc=on'], {ignoreReturnCode: true});
        // 1 is only a warning. Anything else leaves an incomplete archive.
        if (zipCode !== 0 && zipCode !== 1)
            throw new Error(`7z failed with exit code ${zipCode}`);
        await upload(artifact, artifactName, ['C:\\ungoogled-chromium-windows\\artifacts.zip'],
            'C:\\ungoogled-chromium-windows');
        // Only now: until the upload ends, it's the only copy of the progress.
        if (from_artifact) {
            try {
                await artifact.deleteArtifact(previousArtifactName);
            } catch (e) {
                console.error(`Couldn't delete ${previousArtifactName}: ${e}`);
            }
        }
        core.setOutput('finished', false);
    } else {
        throw new Error(`Build failed with exit code ${retCode}`);
    }
}

run().catch(err => core.setFailed(err.message));
