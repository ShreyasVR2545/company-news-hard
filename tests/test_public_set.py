from cnh.public_set import classify, git_blob_sha1


def test_git_blob_sha1_matches_git():
    # `printf 'hello\n' | git hash-object --stdin`
    assert git_blob_sha1(b"hello\n") == "ce013625030ba8dba906f756967f9e9ca394464a"


def test_classify_covers_the_six_categories():
    assert classify("How much did MaxQ Medical raise in its latest funding round?") == "financing"
    assert classify("How much did WRAP Technologies raise in its latest equity offering?") == "financing"
    assert classify("Who became the new CEO of QIAGEN in August 2026?") == "hires"
    assert classify("Whom did Vistagen appoint as Chief Medical Officer?") == "hires"
    assert classify("Which company agreed to acquire OWYN?") == "acquirers"
    assert classify("Which company made the voluntary public takeover offer to acquire HUGO BOSS?") == "acquirers"
    assert classify("Which company completed the acquisition of two power plants?") == "acquirers"
    assert classify("Where did Galderma open its new U.S. and Latin America headquarters?") == "new_offices"
    assert classify("How many employees did Humacyte announce it was laying off?") == "headcount_cuts"
    assert classify("What product did vAuto launch in August 2026?") == "product_launches"
    assert classify("What Liferay offering gives B2B organizations a single view?") == "product_launches"


def test_classify_falls_back_to_other():
    assert classify("Which company selected Caplight to provide independent pricing?") == "other"
