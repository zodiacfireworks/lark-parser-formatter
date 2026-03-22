module.exports = {
    extends: ['@commitlint/config-conventional'],
    rules: {
        // Subject should not be empty
        'subject-empty': [2, 'never'],
        // Subject should not end with period
        'subject-full-stop': [2, 'never', '.'],
        // Subject should be lowercase
        'subject-case': [2, 'always', 'lower-case'],
        // Header max length (type + scope + description)
        'header-max-length': [2, 'always', 72],
        // Body should have leading blank line
        'body-leading-blank': [2, 'always'],
        // Footer should have leading blank line
        'footer-leading-blank': [2, 'always'],
    },
};
