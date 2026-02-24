#!/usr/bin/env node
const { chromium } = require('playwright');

(async () => {
  const browser = await chromium.launch({ headless: false, slowMo: 200 });
  const page = await browser.newPage();
  
  try {
    console.log('Navigating to Gitea...');
    await page.goto('http://localhost:3000', { waitUntil: 'networkidle' });
    await page.waitForTimeout(1000);
    
    // Click Sign In button first
    console.log('Clicking Sign In...');
    await page.click('a:has-text("Sign In")');
    await page.waitForNavigation({ timeout: 10000 });
    await page.waitForTimeout(500);
    
    console.log('Current URL:', page.url());
    
    // Now fill login form
    console.log('Logging in as alfie...');
    await page.fill('input[name="user_name"]', 'alfie');
    await page.fill('input[name="password"]', 'openclaw123');
    await page.click('button[type="submit"]');
    
    await page.waitForNavigation({ timeout: 30000 });
    console.log('✓ Logged in, URL:', page.url());
    
    await page.screenshot({ path: '/tmp/gitea-logged-in.png' });
    
    // Create repository
    console.log('\nCreating repository "openclaw-orchestrator"...');
    await page.goto('http://localhost:3000/repo/create');
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(1000);
    
    await page.fill('input[name="repo_name"]', 'openclaw-orchestrator');
    await page.fill('textarea[name="description"]', 'OpenClaw Digital Twin System - Google Takeout to Persona Chatbot');
    
    // Make public (uncheck private)
    const privateCheckbox = await page.$('input[name="private"]');
    if (privateCheckbox) {
      const isChecked = await privateCheckbox.isChecked();
      if (isChecked) await privateCheckbox.click();
    }
    
    // Initialize with README
    const autoInitCheckbox = await page.$('input[name="auto_init"]');
    if (autoInitCheckbox) await autoInitCheckbox.check();
    
    await page.click('button[type="submit"]');
    await page.waitForNavigation({ timeout: 30000 });
    
    const repoUrl = page.url();
    console.log('Repository URL:', repoUrl);
    
    if (repoUrl.includes('/alfie/openclaw-orchestrator')) {
      console.log('✓ Repository created successfully!');
      await page.screenshot({ path: '/tmp/gitea-repo-created.png' });
      
      // Configure git remote and push
      console.log('\nConfiguring git remote...');
      const { execSync } = require('child_process');
      
      try {
        // Add Gitea remote
        execSync('git remote add gitea http://localhost:3000/alfie/openclaw-orchestrator.git', {
          cwd: '/Users/alfie/.openclaw/workspace-orchestrator',
          stdio: 'inherit'
        });
        console.log('✓ Remote added');
        
        // Push code
        console.log('Pushing code to Gitea...');
        execSync('git push -u gitea main', {
          cwd: '/Users/alfie/.openclaw/workspace-orchestrator',
          stdio: 'inherit'
        });
        console.log('✓ Code pushed successfully!');
        
      } catch (e) {
        console.error('Git error:', e.message);
      }
    }
    
  } catch (error) {
    console.error('Error:', error.message);
    await page.screenshot({ path: '/tmp/gitea-error.png' });
  } finally {
    await browser.close();
    console.log('\nSetup completed.');
  }
})();
