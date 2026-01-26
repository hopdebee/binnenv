const puppeteer = require('puppeteer');

(async () => {
  const browser = await puppeteer.launch();
  const page = await browser.newPage();

  // Enable the Network monitoring
  await page.goto('https://www.window-swap.com/Window'); // Replace with the URL of the webpage you want to inspect
  await page.waitForSelector('.video-container');
  await page.click('.video-container');
  
  // Wait for the network request to complete (you may need to adjust the conditions)
  await page.waitForTimeout(2000); // Wait for 2 seconds as an example

  // Get the URLs from the network log
  const requests = await page.evaluate(() => {
    return Array.from(window.performance.getEntriesByType('resource'), entry => entry.name);
  });

  // get the urls that have "vimeo" in them
  const vimeoUrls = requests.filter(url => url.includes('https://player.vimeo.com/video/'));

  // save the first url of that list to a file in the local folder
    const fs = require('fs');
    fs.writeFile('vimeoUrls.txt', vimeoUrls[0], function (err) {
        if (err) return console.log(err);
        console.log('Saved!');
    });

  console.log(vimeoUrls);

  // // do systemcall to run the python script
  // const { exec } = require("child_process");
  // exec("python3 /home/heopd/binnenv/just_windows_player.py", (error, stdout, stderr) => {
  //   if (error) {
  //       console.log(`error: ${error.message}`);
  //       return;
  //   }
  //   if (stderr) {
  //       //console.log(`stderr: ${stderr}`);
  //       return;
  //   }
  //   console.log(`stdout: ${stdout}`);
  // });

  await browser.close();
})();