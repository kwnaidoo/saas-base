const path = require('path');

module.exports = {
  mode: process.env.NODE_ENV === 'production' ? 'production' : 'development',
  entry: './static/js/chart-bundle.js',
  output: {
    filename: 'chart-bundle.min.js',
    path: path.resolve(__dirname, 'static/js/dist'),
  },
  optimization: {
    minimize: true,
  },
};