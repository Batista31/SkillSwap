// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

contract SkillCertificate {
    struct Certificate {
        uint256 id;
        address user;
        string skill;
        string ipfsHash;
        uint256 issuedAt;
    }
    
    mapping(uint256 => Certificate) public certificates;
    uint256 public certificateCount;
    
    event CertificateIssued(uint256 indexed id, address indexed user, string skill);
    
    function issueCertificate(address _user, string memory _skill, string memory _ipfsHash) public {
        certificateCount++;
        certificates[certificateCount] = Certificate(
            certificateCount,
            _user,
            _skill,
            _ipfsHash,
            block.timestamp
        );
        emit CertificateIssued(certificateCount, _user, _skill);
    }
    
    function getCertificate(uint256 _id) public view returns (Certificate memory) {
        return certificates[_id];
    }
}